#!/bin/bash

# Test Case Creation Examples
# This script demonstrates how to POST test cases to the rApp API

# ========== CONFIGURATION ==========
RAPP_URL="http://192.168.8.35:5000"
GITHUB_TOKEN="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"  # Replace with your token

# ========== EXAMPLE 1: Simple Valid Test Case ==========
echo "======================================"
echo "EXAMPLE 1: Valid Test Case"
echo "======================================"

curl --request POST \
  --url "${RAPP_URL}/tests/1.0.0/create" \
  --header "Authorization: Bearer ${GITHUB_TOKEN}" \
  --header "Content-Type: application/json" \
  --data '{
  "testId": "f1-liteon-joule-simple-test",
  "testType": "BANDWIDTH_SCALING",
  "description": "F1 split test - LiteON O-RU - Joule - CU/DU",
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
    },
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

echo -e "\n\n"

# ========== EXAMPLE 2: Monolithic Test Case ==========
echo "======================================"
echo "EXAMPLE 2: Monolithic Test Case"
echo "======================================"

curl --request POST \
  --url "${RAPP_URL}/tests/1.0.0/create" \
  --header "Authorization: Bearer ${GITHUB_TOKEN}" \
  --header "Content-Type: application/json" \
  --data '{
  "testId": "mono-liteon-joule-test",
  "testType": "BANDWIDTH_SCALING",
  "description": "Monolithic test - LiteON O-RU - Joule",
  "target": {
    "oduUrn": "urn:o-ran:gnb:joule-liteon",
    "cellUrn": "urn:o-ran:cell:joule-liteon",
    "sideloadInstanceId": "139d2f51-b3c2-4a94-a6a3-401464537f23",
    "cluster": "cc1397ba-b1c4-4a3e-bc8d-6af58ef53818"
  },
  "nf": [
    {
      "artifactName": "oai-gnb-fhi-72",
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
        "memory": "32Gi",
        "hugepages": "10Gi"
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

echo -e "\n\n"

# ========== EXAMPLE 3: Timing Windows Test ==========
echo "======================================"
echo "EXAMPLE 3: Timing Windows Test"
echo "======================================"

curl --request POST \
  --url "${RAPP_URL}/tests/1.0.0/create" \
  --header "Authorization: Bearer ${GITHUB_TOKEN}" \
  --header "Content-Type: application/json" \
  --data '{
  "testId": "timing-windows-pegatron-kepler",
  "testType": "TIMING_WINDOWS",
  "description": "Timing windows test with T1a and Ta4 parameters",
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
          {"min": 110, "max": 180}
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

echo -e "\n\n"

# ========== EXAMPLE 4: VALIDATION ONLY (no execution) ==========
echo "======================================"
echo "EXAMPLE 4: Validate Test Case Only"
echo "======================================"

curl --request POST \
  --url "${RAPP_URL}/tests/1.0.0/validate" \
  --header "Authorization: Bearer ${GITHUB_TOKEN}" \
  --header "Content-Type: application/json" \
  --data '{
  "testId": "validation-test",
  "testType": "BANDWIDTH_SCALING",
  "description": "Test validation without execution",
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

echo -e "\n\n"

# ========== EXAMPLE 5: BROKEN TEST CASE (Missing Fields) ==========
echo "======================================"
echo "EXAMPLE 5: Broken Test Case (Missing Fields)"
echo "======================================"

curl --request POST \
  --url "${RAPP_URL}/tests/1.0.0/create" \
  --header "Authorization: Bearer ${GITHUB_TOKEN}" \
  --header "Content-Type: application/json" \
  --data '{
  "testId": "broken-incomplete",
  "testType": "BANDWIDTH_SCALING",
  "target": {
    "oduUrn": "urn:o-ran:gnb:joule-liteon"
  },
  "nf": []
}'

echo -e "\n\n"

# ========== EXAMPLE 6: BROKEN TEST CASE (Invalid Cluster) ==========
echo "======================================"
echo "EXAMPLE 6: Broken Test Case (Invalid Cluster)"
echo "======================================"

curl --request POST \
  --url "${RAPP_URL}/tests/1.0.0/create" \
  --header "Authorization: Bearer ${GITHUB_TOKEN}" \
  --header "Content-Type: application/json" \
  --data '{
  "testId": "broken-bad-cluster",
  "testType": "BANDWIDTH_SCALING",
  "description": "Test with nonexistent cluster",
  "target": {
    "oduUrn": "urn:o-ran:gnb:joule-liteon",
    "cellUrn": "urn:o-ran:cell:joule-liteon",
    "cluster": "invalid-cluster-id-12345"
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

echo -e "\n\n"

# ========== EXAMPLE 7: BROKEN TEST CASE (Nonexistent GitHub Branch) ==========
echo "======================================"
echo "EXAMPLE 7: Broken Test Case (Nonexistent GitHub Branch)"
echo "======================================"

curl --request POST \
  --url "${RAPP_URL}/tests/1.0.0/create" \
  --header "Authorization: Bearer ${GITHUB_TOKEN}" \
  --header "Content-Type: application/json" \
  --data '{
  "testId": "broken-bad-branch",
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
      "branch": "nonexistent-branch-xyz",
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

echo -e "\n\n"

# ========== EXAMPLE 8: BROKEN TEST CASE (Private Repo - No Token) ==========
echo "======================================"
echo "EXAMPLE 8: Broken Test Case (Private Repo - No Token)"
echo "======================================"

curl --request POST \
  --url "${RAPP_URL}/tests/1.0.0/create" \
  --header "Content-Type: application/json" \
  --data '{
  "testId": "broken-private-no-token",
  "testType": "BANDWIDTH_SCALING",
  "description": "Test accessing private repo without token",
  "target": {
    "oduUrn": "urn:o-ran:gnb:joule-liteon",
    "cellUrn": "urn:o-ran:cell:joule-liteon",
    "cluster": "cc1397ba-b1c4-4a3e-bc8d-6af58ef53818"
  },
  "nf": [
    {
      "artifactName": "oai-cu",
      "artifactRepoUrl": "https://github.com/private-org/private-gnb.git",
      "branch": "main",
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

echo -e "\n\n======================================"
echo "Examples Complete!"
echo "======================================"
