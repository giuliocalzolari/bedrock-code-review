import argparse
import logging
import base64
import os
import boto3
import re
import requests
from urllib.parse import urlparse
import random
import time
import fnmatch

# Set up logging
logger = logging.getLogger()
logger.setLevel(logging.INFO)

GLOB_FILES = ["*.py"]

region = os.getenv('REGION', 'eu-west-1')
# Initialize a Boto3 client for Bedrock
bedrock = boto3.client(service_name='bedrock-runtime', region_name=region)
MODEL_ID = os.getenv('BEDROCK_MODEL_ID')
if not MODEL_ID:
    raise ValueError("Bedrock model ID is not set in the environment variables")
# Fetch the GitHub token from environment variables
GITHUB_TOKEN = os.getenv('GITHUB_TOKEN')
if not GITHUB_TOKEN:
    raise ValueError("GitHub token is not set in the environment variables")

headers = {
    "Authorization": f"token {GITHUB_TOKEN}",
    "Content-Type": "application/json"
}

# Modified function to exclude specified folders
def fetch_repository_contents(repo_link, branch, path=""):
    repo_path = urlparse(repo_link).path.strip('/')
    api_endpoint = f"https://api.github.com/repos/{repo_path}/contents/{path}?ref={branch}"
    response = requests.get(api_endpoint, headers=headers)
    response.raise_for_status()

    files = {}
    for item in response.json():
        # Skip folders if they are in the exclude_folders list
        if item["type"] == "dir":
            folder_name = item["path"].split("/")[-1]
            # Recursively fetch contents from the subdirectory
            files.update(fetch_repository_contents(repo_link, branch, item["path"]))
        elif item["type"] == "file":
            # Check if file matches any of the glob patterns
            if not any(fnmatch.fnmatch(item["name"], pattern) for pattern in GLOB_FILES):
                continue
            print(f"Fetching file: {item['path']}")
            file_content = requests.get(item["download_url"], headers=headers).text
            files[item["path"]] = file_content

    return files


def send_prompt_to_bedrock(prompt):
    conversation = [
        {
            "role": "user",
            "content": [{"text": prompt}],
        }
    ]
    streaming_response = bedrock.converse_stream(
        modelId=MODEL_ID,
        messages=conversation,
    )

    output = ""
    # Extract and print the streamed response text in real-time.
    for chunk in streaming_response["stream"]:
        if "contentBlockDelta" in chunk:
            text = chunk["contentBlockDelta"]["delta"]["text"]
            output += text
            # print(text, end="")

    return output

def analyze_code(code):
    prompt = f"""Please analyze the code looking for the following categories reply just with markdown format:
    - potential security vulnerability
    - code style issue
    - performance issue
    - code complexity issue
    - potential bug

Code:
{code}

"""
    analysis = send_prompt_to_bedrock(prompt)
    # print(analysis)
    return analysis

def remediate_code(code, issues):
    # Updated prompt to ask for only code without any extra comments, delimiters, or explanations
    prompt = f"""
Fix the identified issues in the code below
return only the modified code without any explanations, summaries, or code block delimiters

Code:
{code}

Issues identified:
{issues}

"""
    remediation = send_prompt_to_bedrock(prompt)
    remediation = re.sub(r"```[a-z]*", "", remediation).strip()  # Remove ```java or ``` if they exist
    # print(remediation)
    if remediation == code:
        logger.info("No changes made to the code during remediation.")
        return code
    return remediation

def analyze_and_remediate_code(code_repo):
    remediations = {}
    for file_path, file_content in code_repo.items():
        print(f"\n Analyzing file: {file_path}")
        issues = analyze_code(file_content)
        print("\n Remediating...")
        remediated_code = remediate_code(file_content, issues)
        remediations[file_path] = remediated_code
    return remediations

def create_new_branch(event):
    repo_link = event['repository_link']
    remediations = event['remediations']
    base_branch = event['base_branch']
    new_branch_name = event['new_branch_name']

    repo_path = urlparse(repo_link).path.strip('/')
    base_commit = requests.get(f"https://api.github.com/repos/{repo_path}/git/refs/heads/{base_branch}", headers=headers).json()["object"]["sha"]
    if requests.get(f"https://api.github.com/repos/{repo_path}/git/refs/heads/{new_branch_name}", headers=headers).status_code == 200:
        raise ValueError(f"Branch {new_branch_name} already exists.")
    requests.post(f"https://api.github.com/repos/{repo_path}/git/refs", json={"ref": f"refs/heads/{new_branch_name}", "sha": base_commit}, headers=headers)

    blobs = []
    for file_path, remediated_code in remediations.items():
        blob_payload = {
            "content": base64.b64encode(remediated_code.encode()).decode(),
            "encoding": "base64"
        }
        blob_sha = requests.post(f"https://api.github.com/repos/{repo_path}/git/blobs", json=blob_payload, headers=headers).json()["sha"]
        blobs.append({"path": file_path, "mode": "100644", "type": "blob", "sha": blob_sha})

    base_tree_sha = requests.get(f"https://api.github.com/repos/{repo_path}/git/trees/{base_commit}", headers=headers).json()["sha"]
    new_tree_sha = requests.post(f"https://api.github.com/repos/{repo_path}/git/trees", json={"base_tree": base_tree_sha, "tree": blobs}, headers=headers).json()["sha"]
    new_commit_sha = requests.post(f"https://api.github.com/repos/{repo_path}/git/commits", json={"message": "Remediated code", "tree": new_tree_sha, "parents": [base_commit]}, headers=headers).json()["sha"]
    requests.patch(f"https://api.github.com/repos/{repo_path}/git/refs/heads/{new_branch_name}", json={"sha": new_commit_sha}, headers=headers)

    return new_branch_name

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "-b",
        "--branch",
        default=os.getenv('BRANCH', 'main'),
        help="Branch name to fetch the repository from (default: main)",
    )
    parser.add_argument(
        "-r",
        "--repository",
        required=True,
        default=os.getenv('REPO'),
        help="GitHub repository link (e.g.,)"
    )
    args = parser.parse_args()

    try:
        repo_link = args.repository
        branch = args.branch
        new_branch_name = f"code-review-{''.join(random.choices('abcdefghijklmnopqrstuvwxyz0123456789', k=8))}"
        print(" Repository:", repo_link)
        # Fetch repository contents, excluding specified folders
        code_repo = fetch_repository_contents(repo_link, branch)
        print(f" Fetched {len(code_repo)} files from the repository.")
        remediations = analyze_and_remediate_code(code_repo)
        print(f" Generated remediations for {len(remediations)} files.")

        create_branch_event = {
            'repository_link': repo_link,
            'remediations': remediations,
            'base_branch': branch,
            'new_branch_name': new_branch_name
        }

        create_new_branch(create_branch_event)
        return

    except Exception as e:
        logger.error("An error occurred: %s", e, exc_info=True)


if __name__ == "__main__":
    start_time = time.time()
    main()
    end_time = time.time()

    execution_time = end_time - start_time
    print(f"Total execution time: {execution_time:.2f} seconds")



