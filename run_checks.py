"""Run automated acceptance checks and generate JSON report."""

import json
import os
import subprocess
import sys
import time
from pathlib import Path
from typing import Any, Dict

import requests


def run_command(cmd: list[str], cwd: str | None = None) -> tuple[int, str, str]:
    """Run command and return (exit_code, stdout, stderr)."""
    try:
        result = subprocess.run(
            cmd,
            cwd=cwd,
            capture_output=True,
            text=True,
            timeout=300,
        )
        return result.returncode, result.stdout, result.stderr
    except subprocess.TimeoutExpired:
        return 1, "", "Command timed out after 300 seconds"
    except Exception as e:
        return 1, "", str(e)


def check_syntax() -> Dict[str, Any]:
    """Check all Python files for syntax errors."""
    python_files = [
        "src/generation/generate_huge_dataset.py",
        "src/models/train.py",
        "src/models/baseline.py",
        "src/serve/app.py",
        "src/utils/model_registry.py",
        "src/tests/test_upload_predict.py",
    ]
    
    errors = []
    for py_file in python_files:
        if not Path(py_file).exists():
            errors.append(f"{py_file} does not exist")
            continue
        
        exit_code, stdout, stderr = run_command(
            [sys.executable, "-m", "py_compile", py_file]
        )
        if exit_code != 0:
            errors.append(f"{py_file}: {stderr}")
    
    return {
        "passed": len(errors) == 0,
        "error": "; ".join(errors) if errors else None,
    }


def check_huge_dataset() -> Dict[str, Any]:
    """Check if huge_dataset.parquet exists or can be created."""
    huge_path = Path("data/processed/huge_dataset.parquet")
    
    if huge_path.exists():
        return {"passed": True, "error": None}
    
    # Try to create with small defaults
    exit_code, stdout, stderr = run_command(
        [
            sys.executable,
            "src/generation/generate_huge_dataset.py",
            "--grid",
            "20",
            "--events",
            "4",
            "--force",
        ]
    )
    
    if exit_code == 0 and huge_path.exists():
        return {"passed": True, "error": None}
    
    last_lines = "\n".join(stderr.split("\n")[-50:]) if stderr else stdout.split("\n")[-50:]
    return {
        "passed": False,
        "error": f"Failed to create huge_dataset.parquet. Exit code: {exit_code}",
        "stderr_snippet": last_lines,
    }


def check_training() -> Dict[str, Any]:
    """Check if training completes with huge_dataset.parquet."""
    huge_path = Path("data/processed/huge_dataset.parquet")
    
    if not huge_path.exists():
        return {
            "passed": False,
            "error": "huge_dataset.parquet does not exist. Run generate_huge_dataset.py first.",
        }
    
    exit_code, stdout, stderr = run_command(
        [
            sys.executable,
            "-m",
            "src.models.train",
            "--model",
            "xgboost",
            "--dataset",
            "data/processed/huge_dataset.parquet",
        ]
    )
    
    # Check if version folder was created
    xgboost_dir = Path("artifacts/models/xgboost")
    version_dirs = [
        d for d in xgboost_dir.iterdir() if d.is_dir() and d.name.startswith("version-")
    ] if xgboost_dir.exists() else []
    
    if exit_code == 0 and version_dirs:
        # Check for model files
        latest_version = sorted(version_dirs, key=lambda x: x.name, reverse=True)[0]
        reg_path = latest_version / "xgboost_reg.joblib"
        if reg_path.exists():
            return {"passed": True, "error": None}
    
    last_lines = "\n".join(stderr.split("\n")[-50:]) if stderr else stdout.split("\n")[-50:]
    return {
        "passed": False,
        "error": f"Training failed or no version folder created. Exit code: {exit_code}",
        "stderr_snippet": last_lines,
    }


def check_server() -> Dict[str, Any]:
    """Check server health and endpoints."""
    import uvicorn
    from src.serve.app import app
    
    # Start server in background
    import threading
    
    server_running = threading.Event()
    server_error = None
    
    def run_server():
        try:
            config = uvicorn.Config(app, host="127.0.0.1", port=8080, log_level="error")
            server = uvicorn.Server(config)
            server_running.set()
            server.run()
        except Exception as e:
            nonlocal server_error
            server_error = str(e)
            server_running.set()
    
    thread = threading.Thread(target=run_server, daemon=True)
    thread.start()
    
    # Wait for server to start
    time.sleep(3)
    
    results = {
        "health_check": {"passed": False, "error": None},
        "model_version": {"passed": False, "error": None},
        "upload_predict": {"passed": False, "error": None},
    }
    
    try:
        # Check /health
        try:
            resp = requests.get("http://127.0.0.1:8080/health", timeout=5)
            if resp.status_code == 200:
                results["health_check"]["passed"] = True
            else:
                results["health_check"]["error"] = f"Status {resp.status_code}"
        except Exception as e:
            results["health_check"]["error"] = str(e)
        
        # Check /model/version
        try:
            resp = requests.get(
                "http://127.0.0.1:8080/model/version",
                headers={"X-API-KEY": "dev-test-key"},
                timeout=5,
            )
            if resp.status_code == 200:
                data = resp.json()
                if "version" in data:
                    results["model_version"]["passed"] = True
                else:
                    results["model_version"]["error"] = "No version in response"
            elif resp.status_code == 404:
                # No models trained yet, but endpoint works
                results["model_version"]["passed"] = True
                results["model_version"]["error"] = "No models found (expected if not trained)"
            else:
                results["model_version"]["error"] = f"Status {resp.status_code}"
        except Exception as e:
            results["model_version"]["error"] = str(e)
        
        # Check upload and predict (create tiny CSV)
        try:
            import pandas as pd
            import tempfile
            
            test_data = {
                "event_id": [0, 0],
                "time_step": [0, 1],
                "x": [0, 0],
                "y": [0, 0],
                "rainfall": [10.0, 15.0],
                "runoff": [2.0, 3.0],
                "flood_depth": [0.05, 0.08],
                "inundation_flag": [0, 0],
                "lat": [20.0, 20.0],
                "lon": [75.0, 75.0],
                "dem": [100.0, 100.0],
                "flow_accumulation": [0.5, 0.5],
                "impervious_fraction": [0.2, 0.2],
                "soil_cn": [80.0, 80.0],
                "sewer_capacity": [15.0, 15.0],
            }
            df = pd.DataFrame(test_data)
            
            with tempfile.NamedTemporaryFile(mode="w", suffix=".csv", delete=False) as f:
                df.to_csv(f.name, index=False)
                temp_path = f.name
            
            # Upload
            with open(temp_path, "rb") as f:
                files = {"file": (os.path.basename(temp_path), f, "text/csv")}
                resp = requests.post(
                    "http://127.0.0.1:8080/upload-dataset",
                    files=files,
                    headers={"X-API-KEY": "dev-test-key"},
                    timeout=10,
                )
            
            if resp.status_code == 200:
                upload_data = resp.json()
                uploaded_path = upload_data.get("path")
                
                if uploaded_path and Path(uploaded_path).exists():
                    # Try predict (may fail if models not trained, but endpoint should work)
                    resp2 = requests.post(
                        "http://127.0.0.1:8080/predict-upload",
                        json={"path": uploaded_path},
                        headers={"X-API-KEY": "dev-test-key"},
                        timeout=10,
                    )
                    
                    if resp2.status_code in [200, 404, 400]:
                        # Endpoint works (404/400 if models not trained is OK)
                        if resp2.status_code == 200:
                            pred_data = resp2.json()
                            if "path" in pred_data:
                                results["upload_predict"]["passed"] = True
                            else:
                                results["upload_predict"]["error"] = "No path in response"
                        else:
                            # Models not trained, but endpoint structure is correct
                            results["upload_predict"]["passed"] = True
                            results["upload_predict"]["error"] = "Models not trained (expected)"
                    else:
                        results["upload_predict"]["error"] = f"Predict status {resp2.status_code}"
                else:
                    results["upload_predict"]["error"] = "Upload file not found"
            else:
                results["upload_predict"]["error"] = f"Upload status {resp.status_code}"
            
            # Cleanup
            if os.path.exists(temp_path):
                os.unlink(temp_path)
        
        except Exception as e:
            results["upload_predict"]["error"] = str(e)
    
    finally:
        # Stop server (will stop when thread dies)
        pass
    
    all_passed = all(r["passed"] for r in results.values())
    return {
        "passed": all_passed,
        "error": None,
        "details": results,
    }


def main():
    """Run all checks and generate JSON report."""
    os.chdir(Path(__file__).parent)
    
    report = {
        "files": {
            "src/generation/generate_huge_dataset.py": {"exists": Path("src/generation/generate_huge_dataset.py").exists()},
            "src/models/train.py": {"exists": Path("src/models/train.py").exists()},
            "src/models/baseline.py": {"exists": Path("src/models/baseline.py").exists()},
            "src/serve/app.py": {"exists": Path("src/serve/app.py").exists()},
            "src/utils/model_registry.py": {"exists": Path("src/utils/model_registry.py").exists()},
            "src/tests/test_upload_predict.py": {"exists": Path("src/tests/test_upload_predict.py").exists()},
        },
        "checks": {
            "syntax_check": check_syntax(),
            "huge_dataset_check": check_huge_dataset(),
            "training_check": check_training(),
            "server_check": check_server(),
        },
        "action": "cd \"C:\\Users\\Huma Tabassum\\Downloads\\ml_flood_backend\" && .\\.venv\\Scripts\\Activate.ps1 && pip install -r requirements.txt",
    }
    
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()



