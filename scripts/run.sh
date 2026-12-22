#!/usr/bin/env bash
# Sobe a aplicação pelo terminal, opcionalmente com as variáveis de .env.<ambiente>.
#
# Uso: scripts/run.sh [ambiente] [--local] [--jar] [--debug] [-- args do Spring]
#   ambiente  carrega .env.<ambiente> (ex.: dev, trg, prd); sem ele, nenhum .env é exigido
#   --local   ativa o perfil local (application-local); sem ambiente, carrega .env.local se existir
#   --jar     empacota e roda o jar em vez de spring-boot:run
#   --debug   abre o JDWP na porta 5005 (DEBUG_PORT para trocar)
#
# Rode de dentro do projeto: vale o pom.xml mais próximo, da pasta atual para cima.
# Sem --local, vale o application.yml, salvo se SPRING_PROFILES_ACTIVE estiver definido.
#
# Exemplos:
#   scripts/run.sh
#   scripts/run.sh --local
#   scripts/run.sh dev --debug
#   scripts/run.sh trg --local
#   scripts/run.sh prd --jar -- --server.port=8081
set -euo pipefail

env_name=""
use_local=false
mode="mvn"
debug_agent=""
spring_args=()

while [[ $# -gt 0 ]]; do
  case "$1" in
  --local) use_local=true ;;
  --jar) mode="jar" ;;
  --debug) debug_agent="-agentlib:jdwp=transport=dt_socket,server=y,suspend=n,address=*:${DEBUG_PORT:-5005}" ;;
  -h | --help)
    sed -n '2,18p' "$0" | sed 's/^# \{0,1\}//'
    exit 0
    ;;
  --)
    shift
    spring_args=("$@")
    break
    ;;
  -*)
    echo "Opção desconhecida: $1" >&2
    exit 1
    ;;
  *) env_name="$1" ;;
  esac
  shift
done

project_dir="$PWD"
while [[ ! -f "$project_dir/pom.xml" ]]; do
  if [[ -z "$project_dir" ]]; then
    echo "Nenhum pom.xml encontrado a partir de $PWD; rode de dentro do projeto" >&2
    exit 1
  fi
  project_dir="${project_dir%/*}"
done
cd "$project_dir"

env_file=""
if [[ -n "$env_name" ]]; then
  env_file=".env.${env_name}"
  if [[ ! -f "$env_file" ]]; then
    echo "Arquivo $env_file não encontrado (crie a partir de .env.example)" >&2
    exit 1
  fi
elif [[ "$use_local" == true && -f .env.local ]]; then
  env_file=".env.local"
fi

if [[ -n "$env_file" ]]; then
  set -a
  # shellcheck disable=SC1090
  source "./$env_file"
  set +a
fi

profiles="${SPRING_PROFILES_ACTIVE:-}"
[[ "$use_local" == true ]] && profiles="local"
echo ">> projeto: $PWD | env: ${env_file:-nenhum} | perfis: ${profiles:-nenhum (application.yml)} | modo: $mode${debug_agent:+ | debug: ${DEBUG_PORT:-5005}}"

if [[ "$mode" == "jar" ]]; then
  mvn -q -DskipTests -Dmdep.skip=true package
  jar="$(find target -maxdepth 1 -name '*.jar' ! -name '*-plain.jar' | head -n 1)"
  java_opts=()
  [[ -n "$debug_agent" ]] && java_opts+=("$debug_agent")
  [[ -n "$profiles" ]] && spring_args=("--spring.profiles.active=$profiles" "${spring_args[@]}")
  exec java "${java_opts[@]}" -jar "$jar" "${spring_args[@]}"
fi

mvn_args=(-Dmdep.skip=true spring-boot:run)
[[ -n "$profiles" ]] && mvn_args+=("-Dspring-boot.run.profiles=$profiles")
[[ -n "$debug_agent" ]] && mvn_args+=("-Dspring-boot.run.jvmArguments=$debug_agent")
[[ ${#spring_args[@]} -gt 0 ]] && mvn_args+=("-Dspring-boot.run.arguments=${spring_args[*]}")
exec mvn "${mvn_args[@]}"
