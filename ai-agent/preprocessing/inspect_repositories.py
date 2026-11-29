
from huggingface_hub import HfApi

DATASETS = {
    "pentestr1_chat": "supersamdev/pentestr1-chat",
    "cybersecurity_reasoning": "dpevzner/Cybersecurity_Reasoning_Dataset",
    "agentic_red_team": "sh111111111111111/agentic_red_team",
    "nemotron_agentic": "nvidia/Nemotron-Agentic-v1",
    "hermes_function_calling": "NousResearch/hermes-function-calling-v1",
}

api = HfApi()

for name, repo_id in DATASETS.items():
    print("\n" + "=" * 70)
    print(f"DATASET: {name}")
    print(f"REPOSITORY: {repo_id}")
    print("=" * 70)

    try:
        files = api.list_repo_files(
            repo_id=repo_id,
            repo_type="dataset"
        )

        for file_path in files:
            print(" ", file_path)

        print(f"\nTotal files: {len(files)}")

    except Exception as error:
        print(f"Could not inspect repository: {error}")
