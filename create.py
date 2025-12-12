import os

def update_scaffolding_phase5():
    project_name = "aegis_core"
    base_path = os.path.join(os.getcwd(), project_name)
    
    # New structures for Phase 5
    new_structure = {
        "src": {
            "federated": [
                "__init__.py", 
                "server.py",      # Central Aggregator (HQ)
                "client.py",      # Hospital Node
                "aggregator.py",  # FedAvg Logic
                "security.py",    # Encryption Layer
                "protocol.py"     # Message Definitions
            ]
        },
        "tests": ["test_federated.py"]
    }

    print(f"🚀 Updating Scaffolding for Phase 5 in {base_path}...")

    def build_tree(base_path, structure):
        for name, content in structure.items():
            path = os.path.join(base_path, name)
            
            if isinstance(content, dict):
                os.makedirs(path, exist_ok=True)
                if "src" in path or "tests" in path:
                    init_file = os.path.join(path, "__init__.py")
                    if not os.path.exists(init_file):
                        open(init_file, 'a').close()
                build_tree(path, content)
                
            elif isinstance(content, list):
                os.makedirs(path, exist_ok=True)
                for file_name in content:
                    file_path = os.path.join(path, file_name)
                    if not os.path.exists(file_path):
                        with open(file_path, 'w') as f:
                            pass 

    build_tree(base_path, new_structure)
    print("✅ Phase 5 Structure Updated.")

if __name__ == "__main__":
    update_scaffolding_phase5()