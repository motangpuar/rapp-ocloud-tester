# orchestrator.py: test case validation and CLI client
import json
import os
import subprocess
import time
from datetime import datetime
from typing import Any, Dict, List, Tuple

import requests

# Optional imports for visualization/analysis (not needed for core validation)
try:
    import pandas as pd
except ImportError:
    pd = None
    print("[WARN] pandas not available - analysis functions will be limited")

try:
    import seaborn as sns
except ImportError:
    sns = None
    print("[WARN] seaborn not available - plotting will be limited")

try:
    import matplotlib.pyplot as plt
except ImportError:
    plt = None
    print("[WARN] matplotlib not available - plotting will be limited")

try:
    import numpy as np
except ImportError:
    np = None
    print("[WARN] numpy not available - numerical analysis will be limited")

try:
    from jsonschema import ValidationError, validate
except ImportError:
    print("[WARN] jsonschema not available - schema validation will be skipped")
    validate = None
    ValidationError = Exception

RAPP_URL = os.getenv("RAPP_URL", "http://192.168.8.35:5000")
NFO_BASE_URL = os.getenv("NFO_BASE_URL", "http://192.168.8.35:8080")
INSTANCE_ID = "be0cc18b-1b8e-4b58-a2bc-9f4681ac6142"

TEST_TYPE = "TIMING_WINDOWS"


# ========== JSON SCHEMA VALIDATION ==========

TEST_CASE_SCHEMA = {
    "type": "object",
    "required": ["testId", "testType", "description", "target", "nf", "execution"],
    "properties": {
        "testId": {
            "type": "string",
            "minLength": 1,
            "pattern": "^[a-zA-Z0-9_-]+$"
        },
        "testType": {
            "type": "string",
            "enum": ["BANDWIDTH_SCALING", "TIMING_WINDOWS", "LATENCY", "THROUGHPUT"]
        },
        "description": {"type": "string"},
        "target": {
            "type": "object",
            "required": ["oduUrn", "cellUrn", "cluster"],
            "properties": {
                "oduUrn": {"type": "string"},
                "cellUrn": {"type": "string"},
                "cluster": {"type": "string", "minLength": 1},
                "sideloadInstanceId": {"type": "string"},
                "ptpInterface": {"type": "string"}
            }
        },
        "nf": {
            "type": "array",
            "minItems": 1,
            "items": {
                "type": "object",
                "required": ["artifactName", "artifactRepoUrl", "branch", "image"],
                "properties": {
                    "artifactName": {"type": "string", "minLength": 1},
                    "artifactRepoUrl": {"type": "string", "format": "uri"},
                    "branch": {"type": "string", "minLength": 1},
                    "image": {
                        "type": "object",
                        "required": ["repository", "version"],
                        "properties": {
                            "repository": {"type": "string", "minLength": 1},
                            "version": {"type": "string", "minLength": 1}
                        }
                    },
                    "parameters": {"type": "object"},
                    "baseline": {"type": "object"},
                    "extra": {"type": "object"}
                }
            }
        },
        "execution": {
            "type": "object",
            "properties": {
                "runsPerCase": {"type": "integer", "minimum": 1, "maximum": 100},
                "stabilizationTime": {"type": "integer", "minimum": 0, "maximum": 600},
                "iperfDuration": {"type": "integer", "minimum": 1, "maximum": 3600}
            }
        },
        "image": {"type": "object"}
    }
}


class ValidationError(Exception):
    """Custom validation exception"""
    def __init__(self, message, errors=None):
        self.message = message
        self.errors = errors or []
    
    def to_dict(self):
        return {
            "status": "VALIDATION_FAILED",
            "message": self.message,
            "errors": self.errors
        }


# ========== VALIDATION METHODS ==========

class TestCaseValidator:
    """Comprehensive test case validation with cluster and GitHub checks"""
    
    def __init__(self, nfo_base_url=NFO_BASE_URL):
        self.nfo_base_url = nfo_base_url
        self.errors = []
    
    def validate_schema(self, test_data: Dict) -> Tuple[bool, List[str]]:
        """Validate JSON schema"""
        # Skip schema validation if jsonschema not available
        if validate is None:
            print("[WARN] jsonschema not available, skipping schema validation")
            return True, []
        
        try:
            validate(instance=test_data, schema=TEST_CASE_SCHEMA)
            return True, []
        except ValidationError as e:
            error_msg = f"Schema validation failed: {e.message} at path: {list(e.path)}"
            return False, [error_msg]
    
    def validate_required_fields(self, test_data: Dict) -> Tuple[bool, List[str]]:
        """Check for missing required fields"""
        errors = []
        required_fields = {
            "testId": "Test case identifier",
            "testType": "Test type (BANDWIDTH_SCALING, TIMING_WINDOWS, etc)",
            "description": "Test description",
            "target": "Target cluster and ODU information",
            "nf": "Network function definitions",
            "execution": "Execution parameters"
        }
        
        for field, description in required_fields.items():
            if field not in test_data or not test_data[field]:
                errors.append(f"Missing required field: '{field}' ({description})")
        
        # Check target fields
        target = test_data.get("target", {})
        target_required = ["oduUrn", "cellUrn", "cluster"]
        for field in target_required:
            if field not in target or not target[field]:
                errors.append(f"Missing target field: '{field}'")
        
        # Check NF fields
        nf_list = test_data.get("nf", [])
        if not nf_list:
            errors.append("No network functions defined in 'nf' array")
        else:
            for idx, nf in enumerate(nf_list):
                nf_required = ["artifactName", "artifactRepoUrl", "branch", "image"]
                for field in nf_required:
                    if field not in nf or not nf[field]:
                        errors.append(f"NF[{idx}] missing required field: '{field}'")
                
                # Check image fields
                image = nf.get("image", {})
                if not image.get("repository"):
                    errors.append(f"NF[{idx}] missing image.repository")
                if not image.get("version"):
                    errors.append(f"NF[{idx}] missing image.version")
        
        return len(errors) == 0, errors
    
    def validate_cluster_health(self, cluster_id: str) -> Tuple[bool, str]:
        """Validate cluster connectivity via NFO test_connection endpoint"""
        try:
            # Use NFO's test_connection endpoint to validate cluster
            url = f"{self.nfo_base_url}/api/kubernetes-clusters/{cluster_id}/test_connection/"
            
            resp = requests.post(
                url,
                timeout=30,  # Allow longer timeout for connection test
                json={}
            )
            
            if resp.status_code == 200:
                result_data = resp.json()
                
                # Check if connection was successful (NFO returns "status": "CONNECTED" or "connected": true)
                is_connected = result_data.get("connected") or result_data.get("status") == "CONNECTED"
                if is_connected:
                    last_check = result_data.get("last_check", "unknown")
                    return True, f"Cluster {cluster_id} is connected (checked: {last_check})"
                else:
                    status = result_data.get("status", "unknown")
                    return False, f"Cluster connection failed: {status}"
            
            elif resp.status_code == 404:
                return False, f"Cluster {cluster_id} not found in NFO (404)"
            
            elif resp.status_code == 400:
                error_data = resp.json()
                return False, f"Invalid cluster request: {error_data.get('detail', 'Bad request')}"
            
            else:
                return False, f"Cluster validation failed (HTTP {resp.status_code}): {resp.text[:200]}"
        
        except requests.Timeout:
            return False, f"Cluster connection test timed out (cluster: {cluster_id})"
        except requests.ConnectionError as e:
            return False, f"Cannot reach NFO service (connection error): {str(e)}"
        except Exception as e:
            return False, f"Cluster validation error: {str(e)}"
    
    def validate_github_branch(self, repo_url: str, branch: str, token: str = None) -> Tuple[bool, str]:
        """Validate GitHub repo and branch exist"""
        try:
            # Extract repo path from URL
            if not repo_url:
                return False, "Empty repository URL"
            
            # Handle various GitHub URL formats
            if "github.com" not in repo_url:
                return False, f"Repository is not on GitHub: {repo_url}"
            
            # Extract owner/repo
            repo_path = repo_url.replace("https://", "").replace(".git", "").replace("@github.com", "/")
            if "@" in repo_path:
                repo_path = repo_path.split("@", 1)[1]
            
            parts = repo_path.split("/")
            if len(parts) < 2:
                return False, f"Invalid GitHub URL format: {repo_url}"
            
            owner, repo = parts[-2], parts[-1]  # Use last two parts: owner/repo
            
            # Use git ls-remote to check branch
            # If token provided, embed it in the URL to avoid interactive authentication
            if token:
                git_url = f"https://oauth:{token}@github.com/{owner}/{repo}.git"
            else:
                git_url = f"https://github.com/{owner}/{repo}.git"
            
            cmd = f"git ls-remote --heads {git_url} {branch}"
            
            try:
                result = subprocess.run(
                    cmd,
                    shell=True,
                    capture_output=True,
                    timeout=10,
                    text=True,
                    env={**os.environ, "GIT_TERMINAL_PROMPT": "0"}  # Disable interactive prompts
                )
                
                if result.returncode == 0 and result.stdout.strip():
                    return True, f"Branch '{branch}' exists in {owner}/{repo}"
                else:
                    return False, f"Branch '{branch}' not found in {owner}/{repo}"
            
            except subprocess.TimeoutExpired:
                return False, f"GitHub branch check timed out for {repo_url}"
        
        except Exception as e:
            return False, f"GitHub validation error: {str(e)}"
    
    def validate_all(self, test_data: Dict, token: str = None) -> Dict[str, Any]:
        """Run all validations and return comprehensive report"""
        validation_result = {
            "testId": test_data.get("testId", "unknown"),
            "status": "VALID",
            "checks": {},
            "errors": []
        }
        
        # 1. Schema validation
        schema_valid, schema_errors = self.validate_schema(test_data)
        validation_result["checks"]["schema"] = {
            "status": "PASS" if schema_valid else "FAIL",
            "errors": schema_errors
        }
        if not schema_valid:
            validation_result["errors"].extend(schema_errors)
            validation_result["status"] = "FAILED"
            return validation_result
        
        # 2. Required fields validation
        fields_valid, field_errors = self.validate_required_fields(test_data)
        validation_result["checks"]["required_fields"] = {
            "status": "PASS" if fields_valid else "FAIL",
            "errors": field_errors
        }
        if not fields_valid:
            validation_result["errors"].extend(field_errors)
            validation_result["status"] = "FAILED"
            return validation_result
        
        # 3. Cluster health check
        cluster_id = test_data["target"]["cluster"]
        cluster_valid, cluster_msg = self.validate_cluster_health(cluster_id)
        validation_result["checks"]["cluster_health"] = {
            "status": "PASS" if cluster_valid else "FAIL",
            "message": cluster_msg,
            "cluster_id": cluster_id
        }
        if not cluster_valid:
            validation_result["errors"].append(f"Cluster validation failed: {cluster_msg}")
            validation_result["status"] = "FAILED"
        
        # 4. GitHub branch validation for each NF
        github_checks = []
        all_nf_valid = True
        
        for idx, nf in enumerate(test_data.get("nf", [])):
            repo_url = nf.get("artifactRepoUrl")
            branch = nf.get("branch")
            
            nf_valid, nf_msg = self.validate_github_branch(repo_url, branch, token)
            github_checks.append({
                "artifact": nf.get("artifactName"),
                "repository": repo_url,
                "branch": branch,
                "status": "PASS" if nf_valid else "FAIL",
                "message": nf_msg
            })
            
            if not nf_valid:
                all_nf_valid = False
                validation_result["errors"].append(f"NF[{idx}] {nf.get('artifactName')}: {nf_msg}")
        
        validation_result["checks"]["github_branches"] = {
            "status": "PASS" if all_nf_valid else "FAIL",
            "checks": github_checks
        }
        
        if not all_nf_valid:
            validation_result["status"] = "FAILED"
        
        # Final status
        if validation_result["status"] == "VALID" and cluster_valid and all_nf_valid:
            validation_result["status"] = "VALID"
        
        return validation_result


PARAM_RANGES = {
    "TIMING_WINDOWS": {
        "T1a_cp_dl": [
            {"min": 285, "max": 429},
            {"min": 285, "max": 470},
            {"min": 285, "max": 550}
        ],
        "Ta4": [
            {"min": 110, "max": 180},
            {"min": 110, "max": 280}
        ],
        "runs_per_case": 2
    }
}


# ========== ORCHESTRATION FUNCTIONS ==========

def validate_test_case(test_data: Dict, token: str = None) -> Dict[str, Any]:
    """
    Validate test case before submission.
    
    Returns validation report with:
    - Schema validation
    - Required fields check
    - Cluster health status
    - GitHub repo/branch validation
    """
    validator = TestCaseValidator(nfo_base_url=NFO_BASE_URL)
    return validator.validate_all(test_data, token=token)


def validate_and_submit_test(test_data: Dict, token: str = None, validate_only: bool = False) -> Dict[str, Any]:
    """
    Comprehensive test submission with validation.
    
    Args:
        test_data: Test case JSON/dict
        token: GitHub token for private repos
        validate_only: If True, only validate without submitting
    
    Returns:
        {
            "status": "SUBMITTED" | "VALIDATION_FAILED",
            "testId": str,
            "validation": {...},
            "submission": {...},
            "errors": [...]
        }
    """
    result = {
        "testId": test_data.get("testId"),
        "status": "PENDING",
        "validation": {},
        "submission": {},
        "errors": []
    }
    
    # Step 1: Validate test case
    print(f"\n[VALIDATE] Testing: {result['testId']}")
    validation_result = validate_test_case(test_data, token=token)
    result["validation"] = validation_result
    
    # Print validation details
    for check_name, check_result in validation_result["checks"].items():
        status = check_result.get("status", "UNKNOWN")
        print(f"  [{status}] {check_name}")
        
        if status == "FAIL":
            if "errors" in check_result:
                for error in check_result["errors"]:
                    print(f"       └─ {error}")
            if "message" in check_result:
                print(f"       └─ {check_result['message']}")
            if "checks" in check_result:
                for sub_check in check_result["checks"]:
                    sub_status = sub_check.get("status", "UNKNOWN")
                    print(f"       [{sub_status}] {sub_check.get('artifact', sub_check.get('repository'))}")
                    if "message" in sub_check:
                        print(f"           └─ {sub_check['message']}")
    
    if validation_result["status"] != "VALID":
        result["status"] = "VALIDATION_FAILED"
        result["errors"] = validation_result["errors"]
        print(f"  [FAIL] Validation failed for {result['testId']}")
        return result
    
    # If validate_only, stop here
    if validate_only:
        result["status"] = "VALIDATION_PASSED"
        print(f"  [PASS] All validations passed for {result['testId']}")
        return result
    
    # Step 2: Submit to rApp
    print("  [SUBMIT] Sending to rApp...")
    try:
        headers = {
            "Content-Type": "application/json"
        }
        if token:
            headers["Authorization"] = f"Bearer {token}"
        
        resp = requests.post(
            f"{RAPP_URL}/tests/1.0.0/create",
            json=test_data,
            headers=headers,
            timeout=30
        )
        
        if resp.status_code in [200, 201]:
            resp_data = resp.json()
            result["status"] = "SUBMITTED"
            result["submission"] = resp_data
            print(f"  [SUCCESS] Test submitted: {result['testId']}")
        else:
            result["status"] = "SUBMISSION_FAILED"
            result["submission"] = {
                "status_code": resp.status_code,
                "response": resp.text
            }
            result["errors"].append(f"rApp submission failed (HTTP {resp.status_code})")
            print(f"  [FAIL] rApp submission failed: {resp.status_code}")
    
    except Exception as e:
        result["status"] = "SUBMISSION_ERROR"
        result["submission"] = {"error": str(e)}
        result["errors"].append(str(e))
        print(f"  [ERROR] Submission error: {str(e)}")
    
    return result


def generate_test_cases_yaml():
    """Generate test case YAML files from parameter ranges"""
    params = PARAM_RANGES[TEST_TYPE]
    runs = params.get('runs_per_case', 2)

    # Get ODUs from TEIV
    resp = requests.get(f"{RAPP_URL}/teiv/odus")
    odus = resp.json()['odus']

    test_cases = []
    counter = 0

    for odu in odus:
        odu_urn = odu['urn']
        vendor_name = odu['name'].lower()

        # Map to cell URN (assumes pattern)
        cell_urn = odu_urn.replace(':gnb:', ':cell:').replace('-lavoisier', '-cell-1').replace('-joule', '-cell-1')
    """Generate test case YAML files from parameter ranges"""
    params = PARAM_RANGES[TEST_TYPE]
    runs = params.get('runs_per_case', 2)

    # Get ODUs from TEIV
    resp = requests.get(f"{RAPP_URL}/teiv/odus")
    odus = resp.json()['odus']

    test_cases = []
    counter = 0

    for odu in odus:
        odu_urn = odu['urn']
        vendor_name = odu['name'].lower()

        # Map to cell URN (assumes pattern)
        cell_urn = odu_urn.replace(':gnb:', ':cell:').replace('-lavoisier', '-cell-1').replace('-joule', '-cell-1')

        # Generate all parameter combinations
        t1a_values = params['T1a_cp_dl']
        ta4_values = params.get('Ta4', [])

        for t1a in t1a_values:
            for ta4 in ta4_values:
                test_id = f"tw-{vendor_name}-{counter:02d}"

                test_case = {
                    'testId': test_id,
                    'testType': 'TIMING_WINDOWS',
                    'description': f"Timing test {vendor_name} - T1a({t1a['min']},{t1a['max']}) Ta4({ta4['min']},{ta4['max']})",
                    'target': {
                        'oduUrn': odu_urn,
                        'cellUrn': cell_urn
                    },
                    'parameters': {
                        'T1a_cp_dl': t1a,
                        'Ta4': ta4
                    },
                    'execution': {
                        'runsPerCase': runs,
                        'stabilizationTime': 30
                    }
                }

                test_cases.append(test_case)
                counter += 1

    return test_cases


def create_test_yaml_files(test_cases):
    """Write test cases to YAML files"""
    import os

    import yaml

    os.makedirs('test_cases/timing_windows', exist_ok=True)

    for tc in test_cases:
        filename = f"test_cases/timing_windows/{tc['testId']}.yaml"
        with open(filename, 'w') as f:
            yaml.dump(tc, f, default_flow_style=False)
        print(f"[CREATE] {filename}")


def load_tests_to_rapp():
    """Load test cases into rApp"""
    resp = requests.post(f"{RAPP_URL}/tests/load")
    result = resp.json()
    print(f"[LOAD] {result['count']} tests loaded")
    return result['loaded']


def run_test_via_rapp(test_id):
    """Execute test via rApp API"""
    print(f"\n{'='*60}\nTest {test_id}\n{'='*60}")

    try:
        resp = requests.post(f"{RAPP_URL}/tests/run/{test_id}", timeout=300)

        if resp.status_code == 200:
            result = resp.json()
            print(f"[SUCCESS] Execution ID: {result['execution_id']}")
            print(f"  Runs: {result['results'].get('successful_runs', 0)}")
            print(f"  Throughput: {result['results'].get('avg_throughput_mbps', 0):.1f} Mbps")
            print(f"  RSRP: {result['results'].get('avg_rsrp_dbm', 0):.1f} dBm")
            return result
        else:
            print(f"[FAIL] {resp.status_code}: {resp.text}")
            return None

    except Exception as e:
        print(f"[ERROR] {e}")
        return None


def query_results_from_db():
    """Query test results from rApp database"""
    # This would ideally be an rApp endpoint, but for now use sqlite directly
    import sqlite3

    conn = sqlite3.connect('/root/rapp-gnb-test-farmework/rapp.db')
    cursor = conn.cursor()

    query = """
    SELECT
        te.test_id,
        te.oru_vendor,
        tr.successful_runs,
        tr.avg_throughput_mbps,
        tr.avg_jitter_ms,
        tr.avg_loss_percent,
        tr.avg_rsrp_dbm,
        tr.avg_rsrq_db,
        tr.avg_sinr_db,
        tc.parameters_json
    FROM test_executions te
    JOIN test_results tr ON tr.test_execution_id = te.id
    JOIN test_cases tc ON tc.test_id = te.test_id
    WHERE te.status = 'completed'
    ORDER BY te.timestamp DESC
    """

    cursor.execute(query)
    rows = cursor.fetchall()
    conn.close()

    results = []
    for row in rows:
        results.append({
            'test_id': row[0],
            'oru': row[1],
            'successful_runs': row[2],
            'avg_throughput_mbps': row[3],
            'avg_jitter_ms': row[4],
            'avg_loss_percent': row[5],
            'avg_rsrp_dbm': row[6],
            'avg_rsrq_db': row[7],
            'avg_sinr_db': row[8],
            'params': json.loads(row[9]) if row[9] else {}
        })

    return results


def plot_test_results(results, timestamp):
    """Plot aggregated results"""
    if not results:
        print("[WARN] No results to plot")
        return

    fig, axes = plt.subplots(2, 3, figsize=(18, 10))
    fig.suptitle(f'O-RAN Test Results - {timestamp}', fontsize=16, fontweight='bold')

    test_ids = [r['test_id'] for r in results]
    colors = ['#ff7f0e' if 'pegatron' in r['oru'].lower() else '#1f77b4' for r in results]

    def plot_metric(ax, key, title, ylabel):
        data = [r.get(key, 0) for r in results]
        ax.bar(test_ids, data, color=colors, alpha=0.7)
        ax.set_title(title, fontweight='bold')
        ax.set_ylabel(ylabel)
        ax.tick_params(axis='x', rotation=45, labelsize=8)
        ax.grid(axis='y', alpha=0.3)

    plot_metric(axes[0,0], 'avg_throughput_mbps', 'Throughput', 'Mbps')
    plot_metric(axes[0,1], 'avg_jitter_ms', 'Jitter', 'ms')
    plot_metric(axes[0,2], 'avg_loss_percent', 'Loss', '%')
    plot_metric(axes[1,0], 'avg_rsrp_dbm', 'RSRP', 'dBm')
    plot_metric(axes[1,1], 'avg_rsrq_db', 'RSRQ', 'dB')
    plot_metric(axes[1,2], 'avg_sinr_db', 'SINR', 'dB')

    plt.tight_layout()
    filename = f'results_{timestamp}.png'
    plt.savefig(filename, dpi=150, bbox_inches='tight')
    print(f"[PLOT] Saved to {filename}")
    plt.close()


def main():
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

    print(f"\n{'='*70}")
    print(f"rApp-Integrated Test Suite - {timestamp}")
    print(f"{'='*70}\n")

    # Step 1: Generate test cases
    print("[STEP 1] Generating test cases from parameter ranges...")
    test_cases = generate_test_cases_yaml()
    print(f"  Generated {len(test_cases)} test cases")

    # Step 2: Validate all test cases
    print("\n[STEP 2] Validating test cases...")
    github_token = os.getenv("GITHUB_TOKEN")  # Optional token for private repos
    
    validation_summary = {
        "total": len(test_cases),
        "valid": 0,
        "invalid": 0,
        "validation_errors": []
    }
    
    valid_test_cases = []
    
    for test_case in test_cases:
        validation = validate_test_case(test_case, token=github_token)
        
        if validation["status"] == "VALID":
            validation_summary["valid"] += 1
            valid_test_cases.append(test_case)
            print(f"  ✓ {test_case['testId']}")
        else:
            validation_summary["invalid"] += 1
            validation_summary["validation_errors"].append({
                "testId": test_case["testId"],
                "errors": validation["errors"]
            })
            print(f"  ✗ {test_case['testId']}")
            for error in validation["errors"][:3]:
                print(f"      └─ {error}")
    
    print(f"\n  Validation Summary: {validation_summary['valid']}/{validation_summary['total']} valid")
    
    if validation_summary["invalid"] > 0:
        print(f"  [WARN] {validation_summary['invalid']} test cases failed validation")
    
    # Stop if no valid tests
    if not valid_test_cases:
        print("\n[CRITICAL] No valid test cases to proceed. Exiting.")
        return

    # Step 3: Write valid YAML files
    print("\n[STEP 3] Writing valid test case YAML files...")
    create_test_yaml_files(valid_test_cases)

    # Step 4: Load into rApp
    print("\n[STEP 4] Loading tests into rApp...")
    loaded_tests = load_tests_to_rapp()

    # Step 5: Execute tests
    print("\n[STEP 5] Executing tests via rApp API...")
    for test_id in loaded_tests:
        run_test_via_rapp(test_id)
        time.sleep(10)

    # Step 6: Query results
    print("\n[STEP 6] Querying results from database...")
    results = query_results_from_db()
    print(f"  Retrieved {len(results)} completed tests")

    # Step 7: Plot
    print("\n[STEP 7] Plotting results...")
    plot_test_results(results, timestamp)

    print(f"\n{'='*70}")
    print("Test suite complete")
    print("Summary:")
    print(f"  Total test cases generated: {len(test_cases)}")
    print(f"  Valid test cases: {validation_summary['valid']}")
    print(f"  Invalid test cases: {validation_summary['invalid']}")
    print(f"  Completed executions: {len(results)}")
    print(f"{'='*70}\n")


if __name__ == "__main__":
    import sys
    
    # Support CLI validation mode
    if len(sys.argv) > 1:
        if sys.argv[1] == "validate":
            # Usage: python -m rapp_tester.orchestrator validate <json_file> [--token <token>]
            if len(sys.argv) < 3:
                print("Usage: python -m rapp_tester.orchestrator validate <json_file> [--token <token>]")
                sys.exit(1)
            
            json_file = sys.argv[2]
            token = None
            
            if "--token" in sys.argv:
                token_idx = sys.argv.index("--token") + 1
                token = sys.argv[token_idx]
            
            try:
                with open(json_file, 'r') as f:
                    test_data = json.load(f)
                
                print(f"\n{'='*70}")
                print(f"Validating Test Case: {test_data.get('testId')}")
                print(f"{'='*70}\n")
                
                result = validate_test_case(test_data, token=token)
                
                # Pretty print results
                print(json.dumps(result, indent=2))
                
                # Exit with status code
                sys.exit(0 if result["status"] == "VALID" else 1)
            
            except Exception as e:
                print(f"[ERROR] {str(e)}")
                sys.exit(1)
    
    # Default: run full test suite
    main()
