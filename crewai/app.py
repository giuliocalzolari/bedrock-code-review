from crew import CodeReviewCrew
from dotenv import load_dotenv

load_dotenv()


def analyze_and_improve_repo(repo_url: str):
    """Main function to analyze and improve a GitHub repository"""

    inputs = {
        'repo_url': repo_url,
        'files_changed': ''
    }
    # Execute the crew
    try:
        result = CodeReviewCrew().crew().kickoff(inputs=inputs)
        return result.token_usage.total_tokens
    except Exception as e:
        raise Exception(f"An error occurred while running the crew: {e}")



if __name__ == "__main__":
    # Example usage
    repo_url = "https://github.com/giuliocalzolari/salesforce-timecard"

    print("🚀 Starting GitHub Repository Analysis and Improvement...")
    print(f"📂 Target Repository: {repo_url}")
    print("=" * 60)

    try:
        result = analyze_and_improve_repo(repo_url)
        print("\n✅ Process completed!")
        print(f"📝 Tokens Used: {result}")
    except Exception as e:
        print(f"❌ Error: {e}")
