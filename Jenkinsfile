// Real-Time Urban Mobility Intelligence - CI/CD pipeline
// Checkout -> Preparation -> Tests -> SonarQube + Quality Gate -> Build -> Publish -> Deploy -> Verify
// Credentials (Jenkins store, never in Git): dockerhub (user/token), sonar-token, kubeconfig (file).
pipeline {
  agent any

  options {
    timestamps()
    disableConcurrentBuilds()
    buildDiscarder(logRotator(numToKeepStr: '20'))
    timeout(time: 40, unit: 'MINUTES')
  }

  environment {
    REGISTRY      = 'adamblf'
    BACKEND_IMAGE = "${REGISTRY}/mobility-backend"
    FRONT_IMAGE   = "${REGISTRY}/mobility-frontend"
    PUBLIC_URL    = 'https://mobility.13-39-201-22.sslip.io'
  }

  stages {
    stage('Checkout') {
      steps {
        checkout scm
        script {
          env.VERSION   = readFile('VERSION').trim()
          env.SHORT_SHA = sh(script: 'git rev-parse --short=7 HEAD', returnStdout: true).trim()
          env.IMAGE_TAG = "${env.VERSION}-${env.SHORT_SHA}"
          currentBuild.displayName = "#${env.BUILD_NUMBER} ${env.IMAGE_TAG}"
        }
        echo "Building ${env.IMAGE_TAG} from ${env.GIT_BRANCH}"
      }
    }

    stage('Preparation') {
      steps {
        sh '''
          python3 -m venv .venv
          . .venv/bin/activate
          pip install --quiet --upgrade pip
          pip install --quiet -r requirements-dev.txt
          cd frontend && npm ci --no-audit --no-fund
        '''
      }
    }

    stage('Tests') {
      steps {
        sh '''
          . .venv/bin/activate
          mkdir -p reports
          pytest -q --junitxml=reports/pytest.xml \
            --cov=mobility --cov=starter --cov-report=xml:coverage.xml --cov-report=term
          cd frontend && npx tsc -b && npx vitest run --coverage
        '''
      }
      post {
        always {
          junit allowEmptyResults: true, testResults: 'reports/pytest.xml'
          archiveArtifacts allowEmptyArchive: true, artifacts: 'coverage.xml,frontend/coverage/lcov.info'
        }
      }
    }

    stage('Analyse qualité') {
      steps {
        withSonarQubeEnv('sonarqube') {
          // The scanner runs in a sibling container that shares the Jenkins workspace volume.
          sh '''
            docker run --rm --network ci_default --volumes-from "$(hostname)" -w "$WORKSPACE" \
              -e SONAR_HOST_URL="$SONAR_HOST_URL" -e SONAR_TOKEN="$SONAR_AUTH_TOKEN" \
              sonarsource/sonar-scanner-cli:latest \
              -Dsonar.projectVersion="$IMAGE_TAG" -Dsonar.scm.revision="$GIT_COMMIT"
          '''
        }
        timeout(time: 10, unit: 'MINUTES') {
          waitForQualityGate abortPipeline: true
        }
      }
    }

    stage('Build Docker') {
      steps {
        sh '''
          docker build -f docker/backend.Dockerfile \
            --build-arg VERSION="$IMAGE_TAG" --build-arg VCS_REF="$GIT_COMMIT" \
            -t "$BACKEND_IMAGE:$IMAGE_TAG" -t "$BACKEND_IMAGE:$VERSION" .
          docker build -f docker/frontend.Dockerfile \
            --build-arg VERSION="$IMAGE_TAG" --build-arg VCS_REF="$GIT_COMMIT" \
            -t "$FRONT_IMAGE:$IMAGE_TAG" -t "$FRONT_IMAGE:$VERSION" .
        '''
      }
    }

    stage('Publication') {
      steps {
        withCredentials([usernamePassword(credentialsId: 'dockerhub', usernameVariable: 'DH_USER', passwordVariable: 'DH_TOKEN')]) {
          sh '''
            echo "$DH_TOKEN" | docker login -u "$DH_USER" --password-stdin
            for image in "$BACKEND_IMAGE" "$FRONT_IMAGE"; do
              docker push "$image:$IMAGE_TAG"
              docker push "$image:$VERSION"
            done
            docker logout
          '''
        }
      }
    }

    stage('Déploiement') {
      when { anyOf { branch 'dev'; expression { env.GIT_BRANCH?.endsWith('/dev') } } }
      steps {
        withCredentials([file(credentialsId: 'kubeconfig', variable: 'KUBECONFIG')]) {
          sh '''
            sed -i "s/newTag: .*/newTag: $IMAGE_TAG/" k8s/base/kustomization.yaml
            sed -i "s/app.kubernetes.io\\/version: .*/app.kubernetes.io\\/version: \\"$IMAGE_TAG\\"/" k8s/base/kustomization.yaml
            kubectl apply -k k8s/base
            kubectl -n mobility rollout status deployment/api --timeout=300s
            kubectl -n mobility rollout status deployment/frontend --timeout=300s
          '''
        }
      }
    }

    stage('Vérification') {
      when { anyOf { branch 'dev'; expression { env.GIT_BRANCH?.endsWith('/dev') } } }
      steps {
        withCredentials([file(credentialsId: 'kubeconfig', variable: 'KUBECONFIG')]) {
          sh '''
            kubectl -n mobility get pods,svc,pvc,endpoints -o wide
            kubectl -n mobility get deploy api -o jsonpath='{.spec.template.spec.containers[0].image}{"\\n"}' | grep -q "$IMAGE_TAG"
            kubectl -n mobility exec cassandra-0 -- nodetool status | grep -c '^UN' | grep -q 3
            for i in $(seq 1 20); do
              curl -fsS "$PUBLIC_URL/health" && break
              sleep 6
            done
            curl -fsS "$PUBLIC_URL/health" | grep -q '"database":"up"'
            curl -fsS -o /dev/null "$PUBLIC_URL/"
          '''
        }
      }
    }
  }

  post {
    success { echo "Deployed ${env.IMAGE_TAG} to ${env.PUBLIC_URL}" }
    always  { sh 'docker image prune -f >/dev/null 2>&1 || true' }
  }
}
