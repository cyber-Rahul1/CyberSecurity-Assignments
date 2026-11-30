import subprocess
import os
import sys

repo_dir = r"C:\Users\Rahul\Desktop\CyberSecurity-Assignments"
python_exe = os.path.join(repo_dir, "ai-agent", ".venv-training", "Scripts", "python.exe")
script_path = os.path.join(repo_dir, "ai-agent", "training", "run_full_training.py")
stdout_log = os.path.join(repo_dir, "ai-agent", "outputs", "qwen3_06b_full_bf16_lora_8192", "training_resumed_600.log")

with open(stdout_log, "a", encoding="utf-8") as out_file:
    out_file.write(f"\n{'='*70}\nRESUMING FROM CHECKPOINT-600\n{'='*70}\n")
    out_file.flush()
    proc = subprocess.Popen(
        [python_exe, "-u", script_path],
        cwd=repo_dir,
        stdout=out_file,
        stderr=subprocess.STDOUT
    )
print(f"RESUMED_TRAINING_STARTED_PID: {proc.pid}")
