import os
from crewai import LLM, Agent, Task, Crew, Process
from crewai.project import CrewBase, agent, crew, task
from crewai.agents.agent_builder.base_agent import BaseAgent
import requests
import json
from typing import List, Dict, Any
from dotenv import load_dotenv
from utils.github import GitHubRepoAnalyzerTool, PythonCodeExtractorTool, GitHubPRCreatorTool

load_dotenv()

try:
    bedrock_llm_instance = LLM(
        model=os.environ.get('MODEL_ALIAS', 'bedrock/anthropic.claude-3-sonnet-20240229-v1:0'),
        region_name=os.environ.get('AWS_REGION', 'eu-west-1'),
        api_key=os.environ.get('AWS_BEARER_TOKEN_BEDROCK')
    )
    print("CrewAI LLM instance initialized successfully.")
except Exception as e:
    print(f"ERROR: Failed to initialize CrewAI LLM. Details: {e}")
    print("Please check your model name, base URL, and API key. This indicates an issue with the LLM object setup itself.")
    exit(1)


@CrewBase
class CodeReviewCrew():
    """CodeReviewCrew crew"""

    agents: List[BaseAgent]
    tasks: List[Task]

    # Learn more about YAML configuration files here:
    # Agents: https://docs.crewai.com/concepts/agents#yaml-configuration-recommended
    # Tasks: https://docs.crewai.com/concepts/tasks#yaml-configuration-recommended

    # If you would like to add tools to your agents, you can learn more about it here:
    # https://docs.crewai.com/concepts/agents#agent-tools
    @agent
    def code_analyst(self) -> Agent:
        return Agent(
            config=self.agents_config['code_analyst'], # type: ignore[index]
            tools=[GitHubRepoAnalyzerTool()],
            llm=bedrock_llm_instance,
            verbose=True
        )

    @agent
    def code_reviewer(self) -> Agent:
        return Agent(
            config=self.agents_config['code_reviewer'], # type: ignore[index]
            llm=bedrock_llm_instance,
            verbose=True
        )
    @agent
    def python_developer(self) -> Agent:
        return Agent(
            config=self.agents_config['python_developer'], # type: ignore[index]
            llm=bedrock_llm_instance,
            tools=[PythonCodeExtractorTool()],
            verbose=True,
            max_iter=3,
        )

    @agent
    def github_pr_specialist(self) -> Agent:
        return Agent(
            config=self.agents_config['github_pr_specialist'], # type: ignore[index]
            llm=bedrock_llm_instance,
            tools=[GitHubPRCreatorTool()],
            verbose=True
        )

    @task
    def analyze_repo_task(self) -> Task:
        return Task(
            config=self.tasks_config['analyze_repo_task'], # type: ignore[index]
        )

    @task
    def review_code_task(self) -> Task:
        return Task(
            config=self.tasks_config['review_code_task'], # type: ignore[index]
        )

    @task
    def improve_code_task(self) -> Task:
        return Task(
            config=self.tasks_config['improve_code_task'], # type: ignore[index]
        )

    @task
    def create_pr_task(self) -> Task:
        return Task(
            config=self.tasks_config['create_pr_task'], # type: ignore[index]
        )

    @crew
    def crew(self) -> Crew:
        """Creates the CodeReview crew"""
        # To learn how to add knowledge sources to your crew, check out the documentation:
        # https://docs.crewai.com/concepts/knowledge#what-is-knowledge

        return Crew(
            agents=self.agents, # Automatically created by the @agent decorator
            tasks=self.tasks, # Automatically created by the @task decorator
            process=Process.sequential,
            verbose=True,
        )
