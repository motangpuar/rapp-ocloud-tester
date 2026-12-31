# Test Case API - cURL Examples

## Prerequisites

Set environment variables:
```bash
export RAPP_URL="http://192.168.8.35:5000"
export GITHUB_TOKEN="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"
```

---

## Example 1: Simple Valid Test Case (F1 Split)

**Command Line Only:**
```bash
curl --request POST \
  --url http://192.168.8.35:5000/tests/1.0.0/create \
  --header "Authorization: Bearer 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" \
  --header "Content-Type: application/json" \
  --data '{
  "testId": "f1-liteon-joule-simple",
  "testType": "BANDWIDTH_SCALING",
  "description": "F1 split test - LiteON O-RU - Joule",
  "target": {
    "oduUrn": "urn:o-ran:gnb:joule-liteon",
    "cellUrn": "urn:o-ran:cell:joule-liteon",
    "sideloadInstanceId": "139d2f51-b3c2-4a94-a6a3-401464537f23",
    "cluster": "cc1397ba-b1c4-4a3e-bc8d-6af58ef53818"
  },
  "nf": [
    {
      "artifactName": "oai-cu",
      "artifactRepoUrl": "https://github.com/motangpuar/ocloud-helm-templates.git",
      "branch": "starlingx/liteon",
      "image": {
        "repository": "oaisoftwarealliance/oai-gnb-fhi72",
        "version": "2026.w04"
      },
      "parameters": {
        "wr_isolcpus": [8, 14],
        "iperf_bandwidth_mbps": [100, 400, 700]
      },
      "baseline": {
        "wr_isolcpus": 10,
        "memory": "16Gi",
        "hugepages": "16Gi"
      },
      "extra": {
        "amfhost": "192.168.8.103"
      }
    }
  ],
  "execution": {
    "runsPerCase": 1,
    "stabilizationTime": 30,
    "iperfDuration": 60
  }
}'
```

**Expected Success Response:**
```json
{
  "status": "created",
  "testId": "f1-liteon-joule-simple",
  "filepath": "test_cases/f1-liteon-joule-simple.yaml",
  "message": "Test case created. Use Authorization: Bearer <token> when running."
}
```

---

## Example 2: Validation Only (Check Before Submit)

```bash
curl --request POST \
  --url http://192.168.8.35:5000/tests/1.0.0/validate \
  --header "Authorization: Bearer ${GITHUB_TOKEN}" \
  --header "Content-Type: application/json" \
  --data '{
  "testId": "pre-validation-check",
  "testType": "BANDWIDTH_SCALING",
  "description": "Check if this test case is valid",
  "target": {
    "oduUrn": "urn:o-ran:gnb:joule-liteon",
    "cellUrn": "urn:o-ran:cell:joule-liteon",
    "cluster": "cc1397ba-b1c4-4a3e-bc8d-6af58ef53818"
  },
  "nf": [
    {
      "artifactName": "oai-cu",
      "artifactRepoUrl": "https://github.com/motangpuar/ocloud-helm-templates.git",
      "branch": "starlingx/liteon",
      "image": {
        "repository": "oaisoftwarealliance/oai-gnb-fhi72",
        "version": "2026.w04"
      }
    }
  ],
  "execution": {
    "runsPerCase": 1,
    "stabilizationTime": 30,
    "iperfDuration": 60
  }
}'
```

**Expected Response (Valid):**
```json
{
  "testId": "pre-validation-check",
  "status": "VALID",
  "checks": {
    "schema": {"status": "PASS", "errors": []},
    "required_fields": {"status": "PASS", "errors": []},
    "cluster_health": {
      "status": "PASS",
      "message": "Cluster 'production-k8s' (cc1397ba...) is healthy and reachable"
    },
    "github_branches": {
      "status": "PASS",
      "checks": [{"status": "PASS", "message": "Branch 'starlingx/liteon' exists..."}]
    }
  },
  "errors": []
}
```

---

## Example 3: Test Case with Multiple Parameters (Permutations)

This test will generate 6 permutations (2 wr_isolcpus × 3 iperf_bandwidth_mbps):

```bash
curl --request POST \
  --url http://192.168.8.35:5000/tests/1.0.0/create \
  --header "Authorization: Bearer ${GITHUB_TOKEN}" \
  --header "Content-Type: application/json" \
  --data '{
  "testId": "bandwidth-scaling-full",
  "testType": "BANDWIDTH_SCALING",
  "description": "Bandwidth scaling with multiple parameter combinations",
  "target": {
    "oduUrn": "urn:o-ran:gnb:joule-liteon",
    "cellUrn": "urn:o-ran:cell:joule-liteon",
    "cluster": "cc1397ba-b1c4-4a3e-bc8d-6af58ef53818"
  },
  "nf": [
    {
      "artifactName": "oai-du-fhi-72",
      "artifactRepoUrl": "https://github.com/motangpuar/ocloud-helm-templates.git",
      "branch": "starlingx/liteon",
      "image": {
        "repository": "oaisoftwarealliance/oai-gnb-fhi72",
        "version": "2026.w04"
      },
      "parameters": {
        "wr_isolcpus": [8, 14],
        "iperf_bandwidth_mbps": [100, 400, 700]
      },
      "baseline": {
        "wr_isolcpus": 10,
        "memory": "16Gi",
        "hugepages": "16Gi"
      }
    }
  ],
  "execution": {
    "runsPerCase": 1,
    "stabilizationTime": 30,
    "iperfDuration": 60
  }
}'
```

---

## Example 4: Timing Windows Test

```bash
curl --request POST \
  --url http://192.168.8.35:5000/tests/1.0.0/create \
  --header "Authorization: Bearer ${GITHUB_TOKEN}" \
  --header "Content-Type: application/json" \
  --data '{
  "testId": "timing-windows-test",
  "testType": "TIMING_WINDOWS",
  "description": "Test with T1a and Ta4 timing parameters",
  "target": {
    "oduUrn": "urn:o-ran:gnb:kepler-pegatron",
    "cellUrn": "urn:o-ran:cell:kepler-pegatron",
    "cluster": "cc1397ba-b1c4-4a3e-bc8d-6af58ef53818"
  },
  "nf": [
    {
      "artifactName": "oai-gnb-timing",
      "artifactRepoUrl": "https://github.com/motangpuar/ocloud-helm-templates.git",
      "branch": "main",
      "image": {
        "repository": "oaisoftwarealliance/oai-gnb-fhi72",
        "version": "2026.w04"
      },
      "parameters": {
        "T1a_cp_dl": [
          {"min": 285, "max": 429},
          {"min": 285, "max": 470}
        ],
        "Ta4": [
          {"min": 110, "max": 180},
          {"min": 110, "max": 280}
        ]
      }
    }
  ],
  "execution": {
    "runsPerCase": 2,
    "stabilizationTime": 45,
    "iperfDuration": 120
  }
}'
```

---

## Example 5: ERROR - Missing Required Fields

```bash
curl --request POST \
  --url http://192.168.8.35:5000/tests/1.0.0/create \
  --header "Authorization: Bearer ${GITHUB_TOKEN}" \
  --header "Content-Type: application/json" \
  --data '{
  "testId": "incomplete-test",
  "testType": "BANDWIDTH_SCALING",
  "target": {
    "oduUrn": "urn:o-ran:gnb:joule-liteon"
  },
  "nf": []
}'
```

**Expected Error Response:**
```json
{
  "status": "VALIDATION_FAILED",
  "testId": "incomplete-test",
  "errors": [
    "Missing required field: 'description' (Test description)",
    "Missing required field: 'execution' (Execution parameters)",
    "Missing target field: 'cellUrn'",
    "Missing target field: 'cluster'",
    "No network functions defined in 'nf' array"
  ],
  "checks": {
    "required_fields": {
      "status": "FAIL",
      "errors": [...]
    }
  }
}
```

---

## Example 6: ERROR - Invalid Cluster

```bash
curl --request POST \
  --url http://192.168.8.35:5000/tests/1.0.0/create \
  --header "Authorization: Bearer ${GITHUB_TOKEN}" \
  --header "Content-Type: application/json" \
  --data '{
  "testId": "bad-cluster",
  "testType": "BANDWIDTH_SCALING",
  "description": "Test with nonexistent cluster",
  "target": {
    "oduUrn": "urn:o-ran:gnb:joule-liteon",
    "cellUrn": "urn:o-ran:cell:joule-liteon",
    "cluster": "nonexistent-cluster-id"
  },
  "nf": [
    {
      "artifactName": "oai-cu",
      "artifactRepoUrl": "https://github.com/motangpuar/ocloud-helm-templates.git",
      "branch": "starlingx/liteon",
      "image": {
        "repository": "oaisoftwarealliance/oai-gnb-fhi72",
        "version": "2026.w04"
      }
    }
  ],
  "execution": {
    "runsPerCase": 1,
    "stabilizationTime": 30,
    "iperfDuration": 60
  }
}'
```

**Expected Error Response:**
```json
{
  "status": "FAILED",
  "testId": "bad-cluster",
  "errors": [
    "Cluster validation failed: Cluster nonexistent-cluster-id not found in NFO (404)"
  ],
  "checks": {
    "cluster_health": {
      "status": "FAIL",
      "message": "Cluster nonexistent-cluster-id not found in NFO (404)",
      "cluster_id": "nonexistent-cluster-id"
    }
  }
}
```

---

## Example 7: ERROR - Nonexistent GitHub Branch

```bash
curl --request POST \
  --url http://192.168.8.35:5000/tests/1.0.0/create \
  --header "Authorization: Bearer ${GITHUB_TOKEN}" \
  --header "Content-Type: application/json" \
  --data '{
  "testId": "bad-branch",
  "testType": "BANDWIDTH_SCALING",
  "description": "Test with nonexistent GitHub branch",
  "target": {
    "oduUrn": "urn:o-ran:gnb:joule-liteon",
    "cellUrn": "urn:o-ran:cell:joule-liteon",
    "cluster": "cc1397ba-b1c4-4a3e-bc8d-6af58ef53818"
  },
  "nf": [
    {
      "artifactName": "oai-cu",
      "artifactRepoUrl": "https://github.com/motangpuar/ocloud-helm-templates.git",
      "branch": "nonexistent-branch-xyz789",
      "image": {
        "repository": "oaisoftwarealliance/oai-gnb-fhi72",
        "version": "2026.w04"
      }
    }
  ],
  "execution": {
    "runsPerCase": 1,
    "stabilizationTime": 30,
    "iperfDuration": 60
  }
}'
```

**Expected Error Response:**
```json
{
  "status": "FAILED",
  "testId": "bad-branch",
  "errors": [
    "NF[0] oai-cu: Branch 'nonexistent-branch-xyz789' not found in motangpuar/ocloud-helm-templates"
  ],
  "checks": {
    "github_branches": {
      "status": "FAIL",
      "checks": [{
        "artifact": "oai-cu",
        "repository": "https://github.com/motangpuar/ocloud-helm-templates.git",
        "branch": "nonexistent-branch-xyz789",
        "status": "FAIL",
        "message": "Branch 'nonexistent-branch-xyz789' not found in motangpuar/ocloud-helm-templates"
      }]
    }
  }
}
```

---

## Example 8: ERROR - Missing Authorization Header

```bash
curl --request POST \
  --url http://192.168.8.35:5000/tests/1.0.0/create \
  --header "Content-Type: application/json" \
  --data '{
  "testId": "test-no-token",
  ...
}'
```

**Expected Error Response:**
```json
{
  "error": "Missing Authorization header. Use: Authorization: Bearer <github_token>"
}
```

---

## Quick Reference

| Use Case | Endpoint | Method | Notes |
|----------|----------|--------|-------|
| Create test case | `/tests/1.0.0/create` | POST | Validates + submits |
| Validate only | `/tests/1.0.0/validate` | POST | No execution |
| Run test | `/tests/1.0.0/run/<testId>` | POST | Execute with token |
| List tests | `/tests/1.0.0/list` | GET | No auth required |
| Get results | `/tests/1.0.0/results` | GET | Query DB results |

---

## Tips

1. **Always include Authorization header** with Bearer token
2. **Validate first** using `/validate` endpoint before submitting
3. **Check cluster** ID is correct (use `/nfo/status/<cluster_id>` if unsure)
4. **Verify branch** exists on GitHub (use `git ls-remote` locally)
5. **Keep token fresh** - regenerate if access denied
6. **Use environment variables** to avoid exposing tokens in commands

```bash
# Save examples script
chmod +x test_case_examples.sh
./test_case_examples.sh > test_output.log 2>&1
```
