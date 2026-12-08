
pipeline {
    agent any

    options {
        timestamps()
        disableConcurrentBuilds()
        buildDiscarder(logRotator(numToKeepStr: '20'))
        skipDefaultCheckout(true)
        timeout(time: 60, unit: 'MINUTES')
    }

    triggers {
        pollSCM('*/5 * * * *')
    }

    environment {
        IMAGE_NAME = 'amrmostafa313/flightops-ingestion'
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

        stage('Docker Push') {
            steps {
                timeout(time: 45, unit: 'MINUTES') {
                    withCredentials([usernamePassword(
                        credentialsId: 'dockerhub-credentials',
                        usernameVariable: 'DOCKERHUB_USERNAME',
                        passwordVariable: 'DOCKERHUB_TOKEN'
                    )]) {
                        retry(3) {
                            sh '''
                                set +x
                                umask 077

                                export DOCKER_CONFIG="$(mktemp -d)"

                                cleanup() {
                                    docker logout >/dev/null 2>&1 || true
                                    rm -rf "$DOCKER_CONFIG"
                                }

                                trap cleanup EXIT

                                printf '%s' "$DOCKERHUB_TOKEN" |
                                    docker login \
                                        --username "$DOCKERHUB_USERNAME" \
                                        --password-stdin

                                docker push "${IMAGE_NAME}:${IMAGE_TAG}"

                                docker tag \
                                    "${IMAGE_NAME}:${IMAGE_TAG}" \
                                    "${IMAGE_NAME}:latest"

                                docker push "${IMAGE_NAME}:latest"
                            '''
                        }
                    }
                }
            }
        }
    }

    post {
        success {
            echo "CI/CD succeeded. Image: ${env.IMAGE_NAME}:${env.IMAGE_TAG}"
        }

        failure {
            echo 'CI/CD failed. Review the stage logs.'
        }
    }
}

