import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent / "src"))

from rich import print
from rich.tree import Tree

from agent_obs.tracing.trace_graph.enums import NodeType
from agent_obs.tracing.trace_graph.execution_graph import ExecutionTree
from agent_obs.tracing.trace_graph.trace_node import TraceNode


class TreeRenderer:
    """Builds and renders a Rich tree representation from an ExecutionTree"""

    def __init__(self, execution_tree: ExecutionTree) -> None:
        """Initialize the renderer with the target ExecutionTree instance"""
        self.execution_tree = execution_tree

    def build(self) -> Tree | None:
        """Construct and return a rich.tree.Tree without printing it.

        Returns None if the execution tree has no valid root node.
        """
        if not self.execution_tree.root_node_id:
            return None

        root_node = self.execution_tree.get_node(self.execution_tree.root_node_id)
        if root_node is None:
            return None

        tree = Tree(root_node.node_type.value)
        self._add_children(root_node.node_id, tree)
        return tree

    def _add_children(self, node_id: str, parent_branch: Tree) -> None:
        """Recursively attach child nodes of node_id under parent_branch."""
        for child in self.execution_tree.children(node_id):
            branch = parent_branch.add(child.node_type.value)
            self._add_children(child.node_id, branch)

    def render(self) -> None:
        """Build the Rich tree and print it to the console if non-empty."""
        tree = self.build()
        if tree is not None:
            print(tree)


if __name__ == "__main__":
    execution_tree = ExecutionTree()

    n1 = TraceNode(node_id="1", node_type=NodeType.USER_MESSAGE)
    execution_tree.add_node(n1)

    n2 = TraceNode(node_id="2", node_type=NodeType.AGENT, parent_id="1")
    execution_tree.add_node(n2)

    n3 = TraceNode(node_id="3", node_type=NodeType.TOOL_CALL, parent_id="2")
    execution_tree.add_node(n3)

    n4 = TraceNode(node_id="4", node_type=NodeType.LLM_CALL, parent_id="2")
    execution_tree.add_node(n4)

    renderer = TreeRenderer(execution_tree)
    renderer.render()
