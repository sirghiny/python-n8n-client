from __future__ import annotations

import warnings
from typing import Any

from n8n.models.workflows import Node, Workflow, WorkflowSettings


class WorkflowBuildError(ValueError):
    """Raised when WorkflowBuilder.build() detects an invalid workflow configuration."""


class WorkflowBuilder:
    """Fluent API for assembling n8n workflows without hand-writing the connections dict.

    Usage::

        wf = (
            WorkflowBuilder("My Workflow")
            .add_node(name="Trigger", type="n8n-nodes-base.webhook", type_version=2,
                      position=(-200, 0), parameters={"path": "my-hook"})
            .add_node(name="Process", type="n8n-nodes-base.set", type_version=3,
                      position=(0, 0), parameters={})
            .connect("Trigger", "Process")
            .settings(timezone="UTC")
        )
        workflow_model = wf.build()
    """

    def __init__(self, name: str) -> None:
        self._name = name
        self._nodes: dict[str, Node] = {}
        self._edges: list[tuple[str, str, int]] = []  # (source, target, output_idx)
        self._settings_kwargs: dict[str, Any] = {}

    # ------------------------------------------------------------------
    # Builder methods (all return self for chaining)
    # ------------------------------------------------------------------

    def add_node(
        self,
        *,
        name: str,
        type: str,
        type_version: float = 1,
        position: tuple[float, float] = (0, 0),
        parameters: dict[str, Any] | None = None,
        credentials: dict[str, Any] | None = None,
        **kwargs: Any,
    ) -> WorkflowBuilder:
        """Add a node to the workflow.

        Args:
            name: Unique node name (used as the connection key).
            type: n8n node type identifier, e.g. ``n8n-nodes-base.webhook``.
            type_version: Node type version number.
            position: (x, y) canvas position tuple.
            parameters: Node parameter dict.
            credentials: Node credentials dict.
            **kwargs: Any additional ``Node`` fields (e.g. ``disabled``).
        """
        if name in self._nodes:
            raise WorkflowBuildError(f"Duplicate node name: {name!r}")
        node_kwargs: dict[str, Any] = {
            "name": name,
            "type": type,
            "type_version": type_version,
            "position": list(position),
            "parameters": parameters or {},
        }
        if credentials is not None:
            node_kwargs["credentials"] = credentials
        node_kwargs.update(kwargs)
        node = Node(**node_kwargs)
        self._nodes[name] = node
        return self

    def connect(
        self,
        source: str,
        target: str,
        *,
        source_output: int = 0,
    ) -> WorkflowBuilder:
        """Wire ``source`` output ``source_output`` -> ``target`` input 0.

        Call multiple times with the same ``source`` to create fan-out.
        Use ``source_output=1`` (etc.) for If/Switch nodes with multiple outputs.
        """
        self._edges.append((source, target, source_output))
        return self

    def settings(self, **kwargs: Any) -> WorkflowBuilder:
        """Set workflow-level settings. Accepts the same fields as ``WorkflowSettings``.

        Multiple calls merge settings; later values override earlier ones.
        """
        self._settings_kwargs.update(kwargs)
        return self

    # ------------------------------------------------------------------
    # Build
    # ------------------------------------------------------------------

    def build(self, auto_position: bool = False) -> Workflow:
        """Validate and return a ``Workflow`` model ready for submission to the API.

        Args:
            auto_position: When ``True``, compute left-to-right canvas positions
                automatically based on topological ordering (ignores any
                ``position`` values set via :meth:`add_node`).

        Raises:
            WorkflowBuildError: If any validation rule is violated.
        """
        self._validate()
        if auto_position:
            self._auto_position()
        connections = self._compile_connections()
        return Workflow(
            name=self._name,
            nodes=list(self._nodes.values()),
            connections=connections,
            settings=WorkflowSettings(**self._settings_kwargs),
        )

    # ------------------------------------------------------------------
    # Private helpers
    # ------------------------------------------------------------------

    def _validate(self) -> None:
        errors: list[str] = []

        if not self._nodes:
            errors.append("Workflow must contain at least one node.")

        for source, target, _ in self._edges:
            if source not in self._nodes:
                errors.append(f"Connection references unknown source node: {source!r}")
            if target not in self._nodes:
                errors.append(f"Connection references unknown target node: {target!r}")

        if errors:
            raise WorkflowBuildError("\n".join(errors))

        # Warn on orphan nodes (no inbound or outbound, and not a trigger type)
        connected_sources = {s for s, _, _ in self._edges}
        connected_targets = {t for _, t, _ in self._edges}
        for name, node in self._nodes.items():
            is_trigger = (
                "trigger" in node.type.lower() or "webhook" in node.type.lower()
            )
            has_connection = name in connected_sources or name in connected_targets
            if not has_connection and not is_trigger:
                warnings.warn(
                    f"Node {name!r} has no connections — it will never execute.",
                    UserWarning,
                    stacklevel=3,
                )

    def _compile_connections(self) -> dict[str, Any]:
        connections: dict[str, Any] = {}
        for source, target, output_idx in self._edges:
            source_entry = connections.setdefault(source, {})
            source_outputs: list[list[dict[str, Any]]] = source_entry.setdefault(
                "main", []
            )
            while len(source_outputs) <= output_idx:
                source_outputs.append([])
            source_outputs[output_idx].append(
                {"node": target, "type": "main", "index": 0}
            )
        return connections

    def _auto_position(self) -> None:
        """Simple topological left-to-right layout (200 px x-spacing, 100 px y-spacing)."""
        from collections import defaultdict, deque

        in_degree: dict[str, int] = defaultdict(int)
        out_edges: dict[str, list[str]] = defaultdict(list)

        for name in self._nodes:
            in_degree.setdefault(name, 0)

        for source, target, _ in self._edges:
            in_degree[target] += 1
            out_edges[source].append(target)

        # Kahn's algorithm to get topological order with level tracking
        levels: dict[str, int] = {}
        queue: deque[str] = deque(n for n, d in in_degree.items() if d == 0)
        for name in queue:
            levels[name] = 0

        while queue:
            node_name = queue.popleft()
            for neighbour in out_edges[node_name]:
                in_degree[neighbour] -= 1
                levels[neighbour] = max(levels.get(neighbour, 0), levels[node_name] + 1)
                if in_degree[neighbour] == 0:
                    queue.append(neighbour)

        # Assign positions based on levels, vertically centering them
        x_step, y_step = 200, 100

        # Count total nodes per level first to center them
        total_per_level: dict[int, int] = defaultdict(int)
        for level in levels.values():
            total_per_level[level] += 1

        level_counts: dict[int, int] = defaultdict(int)
        for name, level in levels.items():
            node_obj = self._nodes[name]
            col = level_counts[level]
            total = total_per_level[level]

            # Center the nodes vertically (e.g. if 3 nodes: y = -100, 0, 100)
            y_offset = (col - (total - 1) / 2) * y_step
            node_obj.position = [level * x_step, int(y_offset)]

            level_counts[level] += 1
