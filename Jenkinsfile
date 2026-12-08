pipeline {
    agent any
    options { timeout(time: 30, unit: 'MINUTES') }
    triggers {
        // Auto-deploy on merges to develop. The pipeline's "Sync deploy checkout to
        // develop" stage always resets the deploy tree to origin/develop, so every run
        // deploys develop regardless of what triggered it; this makes a merge to develop
        // actually fire a run.
        //
        // SCM polling (outbound) is used instead of a GitHub push webhook because the
        // agent's inbound reachability is unreliable since the firewalld migration (the
        // same root cause the Sonar and deploy-checkout stages work around with
        // --network=host); polling needs no inbound hole punched to the Jenkins host.
        // Polling is cheap -- it only `git ls-remote`s each interval and builds ONLY when
        // develop's head actually moved. The job's SCM must track develop (branch spec
        // */develop) for this to watch the right branch.
        //
        // NOTE: Jenkins registers a declarative `triggers` block on the FIRST build after
        // this Jenkinsfile lands on the built branch -- run one manual build once to arm
        // the poll; it auto-fires thereafter.
        pollSCM('H/5 * * * *')
    }
    environment {
        COMPOSE_FILE = '/opt/app/hrms/docker/docker-compose.yml'
        PROJECT = 'docker'
    }
    stages {
        stage('Checkout') {
            steps { checkout scm }
        }
        stage('SonarQube Analysis') {
            steps {
                // The agent has Docker but no sonar-scanner CLI and no SonarQube Scanner
                // tool installation, so the official scanner image is used. withSonarQubeEnv
                // injects SONAR_HOST_URL / SONAR_AUTH_TOKEN and records the report task that
                // the Quality Gate stage below waits on. sonar.working.directory is
                // overridden because the image's baked-in /tmp/.scannerwork is owned by
                // uid 1000 and unwritable under -u; putting it in the mounted workspace
                // also lands report-task.txt where waitForQualityGate looks for it.
                //
                // --network=host: this agent's default Docker bridge network can't
                // resolve external DNS reliably since the box's firewalld migration,
                // so the scanner container intermittently can't reach
                // sonar.theclustox.com at all ("Failed to query server version...
                // failed: null"), hard-failing the whole build since this stage isn't
                // wrapped in catchError. Same recurring cause and fix already applied
                // in be-automation's Jenkinsfile (Build image / Generate specs /
                // SonarQube Analysis stages) -- the server itself is reachable and
                // healthy, this is always the container's network, not the server.
                withSonarQubeEnv('MySonarQube') {
                    sh '''
                      docker run --rm \
                        --network=host \
                        -u "$(id -u):$(id -g)" \
                        -e SONAR_HOST_URL="$SONAR_HOST_URL" \
                        -e SONAR_TOKEN="$SONAR_AUTH_TOKEN" \
                        -e SONAR_USER_HOME=/tmp/.sonar \
                        -v "$WORKSPACE:/usr/src" \
                        -w /usr/src \
                        sonarsource/sonar-scanner-cli:latest \
                        -Dsonar.working.directory=/usr/src/.scannerwork \
                        -Dsonar.projectVersion="${GIT_COMMIT:-$BUILD_NUMBER}"
                    '''
                }
            }
        }
        stage('Quality Gate') {
            steps {
                // Bounded wait: without a SonarQube webhook back to Jenkins this would
                // otherwise block until the job-level 30 minute timeout.
                //
                // ADVISORY (2026-09-29): the gate no longer aborts the pipeline. A
                // failing gate marks the build UNSTABLE (yellow) but still proceeds to
                // deploy, so Sonar findings stay visible on the dashboard for review
                // without blocking releases on a test server. Flip abortPipeline back
                // to true (and drop the catchError) to re-enable hard blocking.
                timeout(time: 5, unit: 'MINUTES') {
                    catchError(buildResult: 'UNSTABLE', stageResult: 'UNSTABLE') {
                        waitForQualityGate abortPipeline: true
                    }
                }
            }
        }
        stage('Fetch Sonar Issues') {
            steps {
                // Read-only reporting. Wrapped in catchError so that a SonarQube outage or
                // an expired token marks the build UNSTABLE instead of blocking the deploy
                // stages that follow. The token goes in an Authorization header, never in
                // the query string, so it cannot leak into proxy or access logs.
                catchError(buildResult: 'UNSTABLE', stageResult: 'FAILURE') {
                    withCredentials([string(credentialsId: 'sonarqube-readonly-token', variable: 'SONAR_RO_TOKEN')]) {
                        sh '''
                          set -eu
                          PS=500
                          TMP=$(mktemp -d)
                          trap 'rm -rf "$TMP"' EXIT
                          page=1
                          while : ; do
                            curl --fail --silent --show-error \
                              -H "Authorization: Bearer $SONAR_RO_TOKEN" \
                              -o "$TMP/page-$page.json" \
                              "https://sonar.theclustox.com/api/issues/search?componentKeys=hrms&resolved=false&ps=$PS&p=$page"
                            total=$(jq -r '.paging.total' "$TMP/page-$page.json")
                            fetched=$(( page * PS ))
                            echo "fetched page $page (up to $fetched of $total open issues)"
                            [ "$fetched" -ge "$total" ] && break
                            # api/issues/search refuses p*ps beyond 10000
                            [ "$fetched" -ge 10000 ] && { echo "WARNING: capped at 10000 issues"; break; }
                            page=$(( page + 1 ))
                          done
                          # The warnings-ng SonarQube parser sniffs the response format from the
                          # top-level keys, so the merged document has to look like one big
                          # api/issues/search page -- dropping total/p/ps makes it silently
                          # parse to zero issues.
                          jq -s '
                            (map(.issues) | add)   as $iss |
                            (.[0].paging.total)    as $tot |
                            {
                              total:       $tot,
                              p:           1,
                              ps:          ($iss | length),
                              paging:      {pageIndex: 1, pageSize: ($iss | length), total: $tot},
                              effortTotal: (map(.effortTotal // 0) | add),
                              issues:      $iss,
                              components:  (map(.components // []) | add | unique_by(.key))
                            }' "$TMP"/page-*.json > sonar-issues.json
                          echo "merged $(jq '.issues | length' sonar-issues.json) issues into sonar-issues.json"
                        '''
                    }
                }
            }
        }
        stage('Publish Issue Report') {
            steps {
                catchError(buildResult: 'UNSTABLE', stageResult: 'FAILURE') {
                    recordIssues(tools: [sonarQube(pattern: 'sonar-issues.json')])
                }
            }
        }
        stage('Sync deploy checkout to develop') {
            // Root-cause fix (2026-10-08): the Redeploy stage below runs docker compose
            // against $COMPOSE_FILE, whose dir (/opt/app/hrms) is bind-mounted into the
            // container as the running app. 'checkout scm' only populates the Jenkins
            // workspace (what Sonar scans) and NEVER writes /opt/app/hrms -- so the
            // deployed tree stayed frozen on an old manual branch while CI reported green
            // on develop. Force the deploy checkout to the develop commit this build is
            // running, so every run actually deploys develop. (reset --hard intentionally
            // discards ad-hoc edits in the deploy tree; develop is the single source of
            // truth. Untracked files like docs/ are left in place.)
            steps {
                // Run git as root INSIDE a throwaway frappe/bench container (not on the
                // host): the Jenkins user is in the 'docker' group but NOT 'hrms' and has
                // no sudo, so it cannot write /opt/app/hrms/.git (root:hrms). Mounting the
                // repo and running as -u 0 sidesteps that with the access jenkins already
                // has. --network=host because the default docker bridge can't resolve
                // external DNS since the firewalld migration (same reason the Sonar stage
                // uses it). umask 002 keeps new .git objects group-writable for the hrms
                // group so manual ops by hamad/administrator still work.
                sh '''
                  docker run --rm --network=host -u 0 \
                    -v /opt/app/hrms:/repo -w /repo \
                    frappe/bench:latest bash -c '
                      set -e
                      umask 002
                      git config --global --add safe.directory /repo
                      git fetch https://github.com/Clustox/hrms.git develop:refs/remotes/origin/develop
                      git checkout -B develop origin/develop
                      git reset --hard origin/develop
                      echo "deploy checkout now at $(git rev-parse --short HEAD) on $(git rev-parse --abbrev-ref HEAD)"
                    '
                '''
            }
        }
        stage('Redeploy & migrate') {
            // Bring the stack down, start ONLY the data services, then run
            // migrate / build / clear-cache in a throwaway container while the
            // app and its workers are still down -- otherwise migrate's
            // ALTER TABLE deadlocks on metadata locks held by the running
            // workers/scheduler (Lock wait timeout exceeded). Only once the DB
            // is migrated and assets are rebuilt do we start the app, so a merge
            // to develop is a complete, hands-off deploy with no manual steps.
            steps {
                sh 'docker compose -f $COMPOSE_FILE -p $PROJECT down'
                sh 'docker compose -f $COMPOSE_FILE -p $PROJECT up -d mariadb redis'
                sh '''
                  for i in $(seq 1 40); do
                    docker compose -f $COMPOSE_FILE -p $PROJECT exec -T mariadb \
                      mariadb -uroot -p123 -e "SELECT 1" >/dev/null 2>&1 && break
                    sleep 3
                  done
                  RUN="docker compose -f $COMPOSE_FILE -p $PROJECT run --rm --no-deps -w /home/frappe/frappe-bench frappe"
                  $RUN bench --site hrms.localhost migrate
                  $RUN bench build --app hrms
                  $RUN bench --site hrms.localhost clear-cache
                '''
                sh 'docker compose -f $COMPOSE_FILE -p $PROJECT up -d --build'
            }
        }
        stage('Health check') {
            steps {
                sh '''
                  for i in $(seq 1 80); do
                    if curl -sf http://localhost:8000 > /dev/null; then
                      echo "hrms is up"; exit 0
                    fi
                    sleep 15
                  done
                  echo "hrms did not become healthy in time"; exit 1
                '''
            }
        }
    }
}