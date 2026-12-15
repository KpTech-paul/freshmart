
pipeline {
    agent any

    options {
        timestamps()
        disableConcurrentBuilds()
    }

    environment {
        DOCKER_COMPOSE = 'C:\\Users\\USER\\AppData\\Local\\Programs\\DockerDesktop\\resources\\bin\\docker-compose.exe'

        POSTGRES_USER = 'freshmart_user'
        POSTGRES_PASSWORD = 'FreshMart123'
        POSTGRES_DB = 'freshmart'
        API_HOST_PORT = '8001'
        WEB_HOST_PORT = '8082'
        COMPOSE_PROJECT_NAME = 'freshmart-jenkins'
    }

    stages {

        stage('Checkout') {
            steps {
                checkout scm
            }
        }

        stage('Build images') {
            steps {
                bat '"%DOCKER_COMPOSE%" build'
            }
        }

        stage('Start database') {
            steps {
                bat '"%DOCKER_COMPOSE%" up -d db'

                bat '"%DOCKER_COMPOSE%" exec -T db pg_isready -U %POSTGRES_USER% -d %POSTGRES_DB%'
            }
        }

        stage('Unit tests') {
            steps {
                bat '"%DOCKER_COMPOSE%" run --rm -v "%WORKSPACE%\\backend:/app" api python -m pytest tests/unit -v --junitxml=/app/unit-test-results.xml'
            }

            post {
                always {
                    junit allowEmptyResults: true,
                          testResults: 'backend/unit-test-results.xml'
                }
            }
        }

        stage('Integration tests') {
            steps {
                bat '"%DOCKER_COMPOSE%" exec -T db psql -U %POSTGRES_USER% -d %POSTGRES_DB% -c "DROP DATABASE IF EXISTS freshmart_test WITH (FORCE);"'

                bat '"%DOCKER_COMPOSE%" exec -T db psql -U %POSTGRES_USER% -d %POSTGRES_DB% -c "CREATE DATABASE freshmart_test;"'

                bat '"%DOCKER_COMPOSE%" run --rm -v "%WORKSPACE%\\backend:/app" -e TEST_DATABASE_URL=postgresql+psycopg://freshmart_user:FreshMart123@db:5432/freshmart_test api python -m pytest tests/integration -v --junitxml=/app/integration-test-results.xml'
            }

            post {
                always {
                    junit allowEmptyResults: true,
                          testResults: 'backend/integration-test-results.xml'
                }
            }
        }

        stage('SAST - Bandit') {
            steps {
                bat '"%DOCKER_COMPOSE%" run --rm -v "%WORKSPACE%\\backend:/app" api bandit -r app -c .bandit -f txt -o /app/bandit-report.txt'
            }

            post {
                always {
                    archiveArtifacts artifacts: 'backend/bandit-report.txt',
                                     allowEmptyArchive: true
                }
            }
        }

        stage('Dependency audit') {
            steps {
                bat '"%DOCKER_COMPOSE%" run --rm api pip-audit'
            }
        }

        stage('Deploy with Docker Compose') {
            steps {
                bat '"%DOCKER_COMPOSE%" up -d --build'
            }
        }
    }

    post {
        success {
            echo 'FreshMart pipeline completed successfully. Application remains deployed.'
        }

        failure {
            echo 'FreshMart pipeline failed. Review stage logs and test reports.'
        }
    }
}