# Parse Tree node and serialization

class TreeNode:
    """Represents a node in the parse tree."""

    def __init__(self, label, parent=None):
        self.label = label
        self.children = []
        self.parent = parent

    def add_child(self, child):
        child.parent = self
        self.children.append(child)
        return child

    def to_dict(self):
        """Serialize to a D3-compatible dict."""
        d = {"name": self.label}
        if self.children:
            d["children"] = [c.to_dict() for c in self.children]
        return d
