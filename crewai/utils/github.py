import os
from crewai_tools import BaseTool
from github import Github
import requests
import json
from typing import List, Dict, Any
from dotenv import load_dotenv

load_dotenv()

class GitHubRepoAnalyzerTool(BaseTool):
    name: str = "GitHub Repository Analyzer"
    description: str = "Analyzes a GitHub repository to understand its structure and extract Python files"

    def _run(self, repo_url: str) -> Dict[str, Any]:
        """Extract repository structure and Python files"""
        try:
            # Extract owner and repo name from URL
            parts = repo_url.rstrip('/').split('/')
            owner = parts[-2]
            repo_name = parts[-1]

            g = Github(os.getenv('GITHUB_TOKEN'))
            repo = g.get_repo(f"{owner}/{repo_name}")

            # Get repository contents
            contents = repo.get_contents("")
            python_files = []
            repo_structure = []

            def explore_contents(path):
                try:
                    contents = repo.get_contents(path)
                    for content in contents:
                        if content.type == "dir":
                            repo_structure.append(f"📁 {content.path}")
                            explore_contents(content.path)
                        else:
                            repo_structure.append(f"📄 {content.path}")
                            if content.path.endswith('.py'):
                                python_files.append({
                                    'path': content.path,
                                    'url': content.download_url,
                                    'sha': content.sha
                                })
                except Exception as e:
                    print(f"Error exploring {path}: {e}")

            explore_contents("")

            return {
                'repo_name': repo_name,
                'owner': owner,
                'python_files': python_files,
                'structure': repo_structure,
                'description': repo.description,
                'stars': repo.stargazers_count,
                'language': repo.language
            }
        except Exception as e:
            return {"error": str(e)}

class PythonCodeExtractorTool(BaseTool):
    name: str = "Python Code Extractor"
    description: str = "Extracts Python code content from GitHub repository files"

    def _run(self, file_info: Dict[str, Any]) -> Dict[str, Any]:
        """Extract code content from Python files"""
        try:
            response = requests.get(file_info['url'])
            if response.status_code == 200:
                return {
                    'path': file_info['path'],
                    'content': response.text,
                    'sha': file_info['sha']
                }
            else:
                return {
                    'path': file_info['path'],
                    'error': f"Failed to fetch content: {response.status_code}",
                    'sha': file_info['sha']
                }
        except Exception as e:
            return {
                'path': file_info['path'],
                'error': str(e),
                'sha': file_info['sha']
            }

class GitHubPRCreatorTool(BaseTool):
    name: str = "GitHub PR Creator"
    description: str = "Creates a Pull Request on GitHub with code improvements"

    def _run(self, repo_info: Dict[str, Any], improvements: List[Dict[str, Any]], branch_name: str, pr_title: str, pr_description: str) -> Dict[str, Any]:
        """Create a PR with code improvements"""
        try:
            g = Github(os.getenv('GITHUB_TOKEN'))
            repo = g.get_repo(f"{repo_info['owner']}/{repo_info['repo_name']}")

            # Get main branch reference
            main_branch = repo.get_branch(repo.default_branch)

            # Create new branch
            try:
                repo.create_git_ref(
                    ref=f"refs/heads/{branch_name}",
                    sha=main_branch.commit.sha
                )
            except Exception:
                # Branch might already exist
                pass

            # Create commits for each improved file
            for improvement in improvements:
                file_path = improvement['file_path']
                new_content = improvement['improved_code']

                # Get the current file to get its SHA
                try:
                    file_content = repo.get_contents(file_path, ref=main_branch.name)
                    sha = file_content.sha
                except:
                    sha = None

                # Create or update file
                repo.update_file(
                    path=file_path,
                    message=f"Improve {file_path}: {improvement['summary']}",
                    content=new_content,
                    sha=sha,
                    branch=branch_name
                )

            # Create Pull Request
            pr = repo.create_pull(
                title=pr_title,
                body=pr_description,
                head=branch_name,
                base=main_branch.name
            )

            return {
                'pr_url': pr.html_url,
                'pr_number': pr.number,
                'branch_name': branch_name,
                'success': True
            }
        except Exception as e:
            return {"error": str(e), 'success': False}


