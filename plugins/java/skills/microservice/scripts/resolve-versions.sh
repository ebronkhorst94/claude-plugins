#!/usr/bin/env bash
# Version lookups for the microservice skill.
#
#   resolve-versions.sh initializr            latest stable Boot, highest Java, all supported Java versions
#   resolve-versions.sh check-deps a,b,c      Initializr dependency IDs that don't exist
#   resolve-versions.sh maven <group> <artifact> [n]
#                                             newest n GA versions from Maven Central (default 5)
#
# Maven Central is read from repo1 maven-metadata.xml; the search.maven.org index lags by months.
set -euo pipefail

INITIALIZR="https://start.spring.io"
ACCEPT="Accept: application/vnd.initializr.v2.2+json"

need() {
	command -v "$1" >/dev/null 2>&1 || { echo "error: $1 is required" >&2; exit 2; }
}

metadata() {
	need curl
	need jq
	curl -fsS -H "$ACCEPT" "$INITIALIZR"
}

cmd_initializr() {
	local meta
	meta=$(metadata)
	echo "BOOT=$(jq -r '.bootVersion.default' <<<"$meta")"
	echo "JAVA=$(jq -r '.javaVersion.values[].id' <<<"$meta" | sort -n | tail -1)"
	echo "JAVA_SUPPORTED=$(jq -r '[.javaVersion.values[].id] | join(",")' <<<"$meta")"
}

cmd_check_deps() {
	local ids=${1:?usage: check-deps id1,id2,...}
	local meta known missing=0
	meta=$(metadata)
	known=$(jq -r '.dependencies.values[].values[].id' <<<"$meta")
	for id in ${ids//,/ }; do
		if ! grep -qx -- "$id" <<<"$known"; then
			echo "MISSING $id"
			missing=1
		fi
	done
	[ "$missing" -eq 0 ] && echo "OK"
	return 0
}

cmd_maven() {
	local group=${1:?usage: maven <group> <artifact> [n]}
	local artifact=${2:?usage: maven <group> <artifact> [n]}
	local n=${3:-5}
	need curl
	curl -fsS "https://repo1.maven.org/maven2/${group//.//}/$artifact/maven-metadata.xml" \
		| grep -o '<version>[^<]*</version>' \
		| sed 's/<[^>]*>//g' \
		| grep -viE '[.-](M|RC|alpha|beta|SNAPSHOT)[0-9]*([.-]|$)' \
		| sort -V \
		| tail -"$n"
}

case "${1:-}" in
	initializr) cmd_initializr ;;
	check-deps) shift; cmd_check_deps "$@" ;;
	maven) shift; cmd_maven "$@" ;;
	*)
		sed -n '2,8p' "$0" | sed 's/^# \{0,1\}//'
		exit 1
		;;
esac
