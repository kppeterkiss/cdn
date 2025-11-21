import hashlib
from bisect import bisect_left

class ConsistentHashing:
    def __init__(self, replicas=3):
        self.replicas = replicas  # Number of virtual nodes per real node
        self.ring = {}  # Hash ring
        self.sorted_keys = []  # Sorted list of hash keys
        self.nodes = set()  # Real nodes

    def _hash(self, key):
        """Generate a hash for a given key."""
        return int(hashlib.md5(key.encode('utf-8')).hexdigest(), 16)
    def update_nodes(self,nodes:list[str]):
        nodes_to_be_removed=[]
        for n in self.nodes:
            if n not in nodes:
                nodes_to_be_removed.append(n)
        for n in nodes_to_be_removed:
            self.remove_node(n)
        for n in nodes:
            if n not in self.nodes:
                self.add_node(n)

    def add_node(self, node):
        """Add a node to the hash ring."""
        self.nodes.add(node)
        for i in range(self.replicas):
            virtual_node = f"{node}#{i}"
            hash_key = self._hash(virtual_node)
            self.ring[hash_key] = node
            self.sorted_keys.append(hash_key)
        self.sorted_keys.sort()

    def remove_node(self, node):
        """Remove a node from the hash ring."""
        self.nodes.remove(node)
        for i in range(self.replicas):
            virtual_node = f"{node}#{i}"
            hash_key = self._hash(virtual_node)
            del self.ring[hash_key]
            self.sorted_keys.remove(hash_key)

    def get_node(self, key):
        """Get the node responsible for a given key."""
        if not self.ring:
            return None
        hash_key = self._hash(key)
        idx = bisect_left(self.sorted_keys, hash_key)
        if idx == len(self.sorted_keys):
            idx = 0
        return self.ring[self.sorted_keys[idx]]

# Example usage
if __name__ == "__main__":
    ch = ConsistentHashing(replicas=3)
    ch.add_node("Node1")
    ch.add_node("Node2")
    ch.add_node("Node3")

    print("Key 'my_key' is mapped to:", ch.get_node("my_key"))
    print("Key 'another_key' is mapped to:", ch.get_node("another_key"))

    ch.remove_node("Node2")
    print("After removing Node2, key 'my_key' is mapped to:", ch.get_node("my_key"))
