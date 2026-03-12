pipeline {
  agent any

  parameters {
    string(name: 'JIRA_KEY', defaultValue: 'ES-99888', description: 'Jira ticket key')
  }

  environment {
    ATLASSIAN_BASE_URL = 'https://your-domain.atlassian.net'
    LLM_API_URL = 'https://api.openai.com/v1/chat/completions'
    LLM_MODEL = 'gpt-4.1'
    OUTPUT_DIR = 'output'
    PROMPT_TEMPLATE = 'prompts/testcase_prompt.txt'
  }

  stages {
    stage('Setup') {
      steps {
        sh 'python3 -m venv .venv'
        sh '. .venv/bin/activate && pip install -r requirements.txt'
      }
    }

    stage('Generate Testcases') {
      steps {
        withCredentials([
          string(credentialsId: 'atlassian-email', variable: 'ATLASSIAN_EMAIL'),
          string(credentialsId: 'atlassian-api-token', variable: 'ATLASSIAN_API_TOKEN'),
          string(credentialsId: 'llm-api-key', variable: 'LLM_API_KEY')
        ]) {
          sh '. .venv/bin/activate && python main.py --jira "${JIRA_KEY}" --output-dir "${OUTPUT_DIR}" --prompt "${PROMPT_TEMPLATE}"'
        }
      }
    }
  }

  post {
    always {
      archiveArtifacts artifacts: 'output/*.csv, output/*.xlsx', fingerprint: true
    }
  }
}
