pipeline {
    agent any

    options {
        timestamps()
        disableConcurrentBuilds()
        buildDiscarder(logRotator(numToKeepStr: '20'))
        skipDefaultCheckout(true)
        timeout(time: 20, unit: 'MINUTES')
    }

    triggers {
        pollSCM('H/1 * * * *')
    }

    environment {
        IMAGE_NAME = 'flightops-ingestion'
        PYTHON_IMAGE = 'python:3.11-slim'
    }

    stages {

        stage('Checkout') {
            steps {
                checkout scm
            }
        }

        stage('Lint and Test') {
            steps {
                sh '''
                    docker run --rm \
                        -v "$WORKSPACE:/workspace" \
                        -w /workspace \
                        -e PYTHONDONTWRITEBYTECODE=1 \
                        "$PYTHON_IMAGE" \
                        sh -c "
                            python -m pip install --no-cache-dir -r requirements-dev.txt &&
                            ruff check --no-cache main.py tests &&
                            pytest -q -p no:cacheprovider
                        "
                '''
            }
        }

        stage('Docker Build') {
            steps {
                script {
                    env.IMAGE_TAG = sh(
                        script: 'git rev-parse --short=12 HEAD',
                        returnStdout: true
                    ).trim()
                }

                sh '''
                    docker build --pull --progress=plain \
                        -t "$IMAGE_NAME:$IMAGE_TAG" .
                '''
            }
        }
    }

    post {
        success {
            echo "CI succeeded. Image: ${env.IMAGE_NAME}:${env.IMAGE_TAG}"
        }

        failure {
            echo 'CI failed. Review the stage logs.'
        }

        always {
            echo "Build result: ${currentBuild.currentResult}"
        }
    }
}
