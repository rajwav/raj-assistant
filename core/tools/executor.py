"""Tool Execution Gateway for safe Action Proposal dispatch and Undo Journaling."""

import logging
from pathlib import Path
import time
from typing import Any, Dict, Optional, Tuple
from pydantic import BaseModel, Field

from ..actions.models import ActionProposal, ActionStatus
from ..actions.validator import ActionValidator
from ..memory.database import DatabaseManager
from ..security.audit import SecurityAuditLogger
from ..security.permissions import PermissionRing
from ..security.policy import SecurityPolicyManager
from tools.filesystem import FilesystemTool
from .terminal import SandboxedTerminal

logger = logging.getLogger("raj.tools.executor")


class ExecutionResult(BaseModel):
    """Structured result returned by the ToolExecutor."""

    action_id: str
    tool: str
    success: bool
    data: Dict[str, Any] = Field(default_factory=dict)
    transaction_id: Optional[str] = None
    error_message: Optional[str] = None
    executed_at: float = Field(default_factory=time.time)


class ToolExecutor:
    """The central execution gatekeeper enforcing permission validation, journaling, and tool execution."""

    def __init__(
        self,
        db: Optional[DatabaseManager] = None,
        workspace_dir: Optional[Path | str] = None,
    ):
        self.db = db
        self.validator = ActionValidator()
        self.security = SecurityPolicyManager()
        self.audit = SecurityAuditLogger()
        self.fs_tool = FilesystemTool(base_workspace=workspace_dir)
        self.terminal = SandboxedTerminal(workspace=workspace_dir)

    async def execute(self, proposal: ActionProposal) -> ExecutionResult:
        """Validate, authorize, and execute an ActionProposal."""
        # 1. Action Safety Validation
        is_valid, val_msg = self.validator.validate(proposal)
        if not is_valid:
            proposal.status = ActionStatus.REJECTED
            return ExecutionResult(
                action_id=proposal.id,
                tool=proposal.tool,
                success=False,
                error_message=f"Action validation failed: {val_msg}",
            )

        # 2. Permission Ring Security Evaluation
        perm_eval = self.security.evaluate(proposal)
        self.audit.log_evaluation(proposal.id, proposal.tool, perm_eval)

        if not perm_eval.is_allowed:
            proposal.status = ActionStatus.REJECTED
            return ExecutionResult(
                action_id=proposal.id,
                tool=proposal.tool,
                success=False,
                error_message=f"Blocked by Permission Ring Policy ({perm_eval.ring.value}): {perm_eval.audit_reason}",
            )

        # 3. Tool Dispatch
        try:
            domain, verb = proposal.tool.split(".", 1)

            if domain == "filesystem":
                return await self._execute_filesystem_action(proposal, verb)
            elif domain == "terminal":
                return await self._execute_terminal_action(proposal, verb)

            return ExecutionResult(
                action_id=proposal.id,
                tool=proposal.tool,
                success=False,
                error_message=f"Tool domain '{domain}' is not implemented.",
            )

        except Exception as e:
            logger.error(f"Execution failed for action {proposal.id}: {e}")
            proposal.status = ActionStatus.FAILED
            return ExecutionResult(
                action_id=proposal.id,
                tool=proposal.tool,
                success=False,
                error_message=str(e),
            )

    async def _execute_filesystem_action(self, proposal: ActionProposal, verb: str) -> ExecutionResult:
        """Execute filesystem specific actions with transactional snapshotting."""
        args = proposal.arguments

        # A. filesystem.read (RING_1)
        if verb == "read":
            target_path = args.get("path")
            if not target_path:
                raise ValueError("Missing 'path' argument for filesystem.read")
            
            read_data = self.fs_tool.read_file(target_path)
            proposal.status = ActionStatus.EXECUTED
            proposal.result = read_data
            return ExecutionResult(
                action_id=proposal.id,
                tool=proposal.tool,
                success=True,
                data=read_data,
            )

        # B. filesystem.write (RING_2 with Undo Journaling)
        elif verb == "write":
            target_path = args.get("path")
            content = args.get("content", "")
            if not target_path:
                raise ValueError("Missing 'path' argument for filesystem.write")

            # 1. Pre-Write: snapshot & hash
            before_hash, backup_file_path = self.fs_tool.prepare_write_snapshot(target_path)
            tx_id = f"tx_{proposal.id}"

            # 2. Record Proposal & Transaction Journal in SQLite
            if self.db and self.db._db:
                try:
                    await self.db.record_action_proposal(
                        proposal_id=proposal.id,
                        session_id=None,
                        task_id=proposal.task_id,
                        agent_name="ToolExecutor",
                        intent=proposal.intent,
                        target_tool=proposal.tool,
                        arguments=proposal.arguments,
                        risk_level=proposal.risk_level,
                        status=ActionStatus.APPROVED.value,
                    )
                except Exception:
                    pass

                await self.db.create_transaction(
                    transaction_id=tx_id,
                    proposal_id=proposal.id,
                    action_type=proposal.tool,
                    target_path=str(target_path),
                    before_hash=before_hash,
                    backup_file_path=backup_file_path,
                )

            # 3. Atomic Write
            write_data = self.fs_tool.atomic_write(target_path, content)
            after_hash = write_data["sha256"]

            # 4. Commit Transaction Journal
            if self.db and self.db._db:
                await self.db.commit_transaction(tx_id, after_hash=after_hash)

            proposal.status = ActionStatus.EXECUTED
            proposal.result = write_data

            write_data["transaction_id"] = tx_id
            write_data["before_hash"] = before_hash
            write_data["backup_file_path"] = backup_file_path

            return ExecutionResult(
                action_id=proposal.id,
                tool=proposal.tool,
                success=True,
                data=write_data,
                transaction_id=tx_id,
            )

        # C. filesystem.mkdir (RING_2)
        elif verb == "mkdir":
            target_path = args.get("path")
            create_parents = args.get("create_parents", True)
            if not target_path:
                raise ValueError("Missing 'path' argument for filesystem.mkdir")

            mkdir_data = self.fs_tool.mkdir(target_path, create_parents=create_parents)
            proposal.status = ActionStatus.EXECUTED
            proposal.result = mkdir_data
            return ExecutionResult(
                action_id=proposal.id,
                tool=proposal.tool,
                success=True,
                data=mkdir_data,
            )

        else:
            raise NotImplementedError(f"Filesystem action '{verb}' is not implemented.")

    async def _execute_terminal_action(self, proposal: ActionProposal, verb: str) -> ExecutionResult:
        """Execute sandboxed terminal commands (RING_2) with transaction audit logging."""
        args = proposal.arguments

        if verb == "exec":
            command = args.get("command")
            if not command:
                raise ValueError("Missing 'command' argument for terminal.exec")

            timeout = args.get("timeout", 30.0)
            tx_id = f"tx_{proposal.id}"

            # 1. Record proposal in SQLite for Foreign Key consistency
            if self.db and self.db._db:
                try:
                    await self.db.record_action_proposal(
                        proposal_id=proposal.id,
                        session_id=None,
                        task_id=proposal.task_id,
                        agent_name="ToolExecutor",
                        intent=proposal.intent,
                        target_tool=proposal.tool,
                        arguments=proposal.arguments,
                        risk_level=proposal.risk_level,
                        status=ActionStatus.APPROVED.value,
                    )
                except Exception:
                    pass

            # 2. Execute sandboxed command
            term_res = await self.terminal.execute(command, timeout=timeout)

            # 3. Record in Transaction Journal (reversible = False)
            if self.db and self.db._db:
                await self.db.create_transaction(
                    transaction_id=tx_id,
                    proposal_id=proposal.id,
                    action_type="terminal.exec",
                    target_path=str(command),
                    before_hash=None,
                    backup_file_path=None,
                )
                await self.db.commit_transaction(
                    transaction_id=tx_id,
                    after_hash=f"exit_code:{term_res['exit_code']}",
                )

            is_success = term_res["status"] == "success"
            proposal.status = ActionStatus.EXECUTED if is_success else ActionStatus.FAILED
            proposal.result = term_res

            return ExecutionResult(
                action_id=proposal.id,
                tool=proposal.tool,
                success=is_success,
                data=term_res,
                transaction_id=tx_id,
                error_message=term_res["stderr"] if not is_success else None,
            )

        else:
            raise NotImplementedError(f"Terminal action '{verb}' is not implemented.")

    async def rollback(self, transaction_id: str) -> Dict[str, Any]:
        """Roll back a previous filesystem modification using the transaction journal."""
        if not self.db or not self.db._db:
            return {"success": False, "message": "Database not available for transaction rollback."}

        # Fetch transaction record
        async with self.db._db.execute(
            "SELECT * FROM transaction_journal WHERE id = ?", (transaction_id,)
        ) as cur:
            tx = await cur.fetchone()

        if not tx:
            return {"success": False, "message": f"Transaction '{transaction_id}' not found in journal."}

        # Terminal commands are audit-only (not reversible)
        if tx["action_type"] == "terminal.exec":
            return {
                "success": False,
                "message": f"Transaction {transaction_id} is a terminal command ('{tx['target_path']}') which is audit-only and cannot be rolled back.",
                "transaction_id": transaction_id,
            }

        target_path_str = tx["target_path"]
        backup_file_str = tx["backup_file_path"]
        target_path = self.fs_tool._resolve_path(target_path_str)

        try:
            if backup_file_str and Path(backup_file_str).exists():
                # Restore from previous content snapshot
                backup_bytes = Path(backup_file_str).read_bytes()
                target_path.write_bytes(backup_bytes)
                msg = f"Restored '{target_path.name}' to state before transaction {transaction_id}."
            else:
                # File was newly created in this transaction -> delete on rollback
                if target_path.exists():
                    target_path.unlink()
                    msg = f"Removed newly created file '{target_path.name}' for rollback."
                else:
                    msg = f"File '{target_path.name}' was already removed."

            return {
                "success": True,
                "message": msg,
                "target_path": str(target_path),
                "transaction_id": transaction_id,
            }
        except Exception as e:
            logger.error(f"Rollback failed for transaction {transaction_id}: {e}")
            return {
                "success": False,
                "message": f"Rollback failed: {e}",
                "transaction_id": transaction_id,
            }
