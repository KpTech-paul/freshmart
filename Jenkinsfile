pipeline {
    agent any
    options { timestamps(); disableConcurrentBuilds() }
    environment {
        POSTGRES_USER = 'freshmart_user'
        POSTGRES_PASSWORD = 'FreshMart123'
        POSTGRES_DB = 'freshmart'
        COMPOSE_PROJECT_NAME = 'freshmart-jenkins'
    }
    stages {
        stage('Checkout') {
            steps { checkout scm }
        }
        stage('Build images') {
            steps { bat 'docker compose build' }
        }
        stage('Start database') {
            steps {
                bat 'docker compose up -d db'
                bat 'docker compose exec -T db pg_isready -U %POSTGRES_USER% -d %POSTGRES_DB%'
            }
        }
        stage('Unit tests') {
            steps {
                bat 'docker compose run --rm -v "%WORKSPACE%:/app" api python -m pytest tests/unit -v --junitxml=/app/unit-test-results.xml'
            }
            post { always { junit allowEmptyResults: true, testResults: 'unit-test-results.xml' } }
        }
        stage('Integration tests') {
            steps {
                bat 'docker compose exec -T db psql -U %POSTGRES_USER% -d %POSTGRES_DB% -c "CREATE DATABASE freshmart_test;"'
                bat 'docker compose run --rm -v "%WORKSPACE%:/app" -e TEST_DATABASE_URL=postgresql+psycopg://freshmart_user:FreshMart123@db:5432/freshmart_test api python -m pytest tests/integration -v --junitxml=/app/integration-test-results.xml'
            }
            post { always { junit allowEmptyResults: true, testResults: 'integration-test-results.xml' } }
        }
        stage('SAST - Bandit') {
            steps { bat 'docker compose run --rm -v "%WORKSPACE%:/app" api bandit -r app -c .bandit -f txt -o /app/bandit-report.txt' }
            post { always { archiveArtifacts artifacts: 'bandit-report.txt', allowEmptyArchive: true } }
        }
        stage('Dependency audit') {
            steps { bat 'docker compose run --rm api pip-audit -r requirements.txt' }
        }
        stage('Deploy with Docker Compose') {
            steps { bat 'docker compose up -d --build' }
        }
    }
    post {
        always { bat 'docker compose down --remove-orphans' }
        success { echo 'FreshMart pipeline completed successfully.' }
        failure { echo 'FreshMart pipeline failed. Review stage logs and test reports.' }
    }
}
