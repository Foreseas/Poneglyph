# Publish a Roblox place with Open Cloud in CI: background

## Notes
The Assets API processes uploads asynchronously, which is why publishing returns an operation ID instead of a version number. Only HTTPS requests are supported.

## Result format
CI job that builds the place, uploads it with published true, polls one operation, and succeeds only for a confirmed published revision.

## Example (publish.sh, needs bash, curl and jq)
```bash
#!/usr/bin/env bash
set -euo pipefail
: "${ROBLOX_API_KEY:?missing}" "${PLACE_ID:?missing}"
[[ "$PLACE_ID" =~ ^[1-9][0-9]*$ ]] || { echo "PLACE_ID must be numeric" >&2; exit 1; }
API=https://apis.roblox.com/assets/v1
# printf is a builtin, so the key never appears in curl's arguments
call() { printf 'x-api-key: %s\n' "$ROBLOX_API_KEY" | curl -sS --fail-with-body --connect-timeout 10 -H @- "$@"; }

op=${OPERATION:-}
if [[ -z "$op" ]]; then
  req=$(jq -nc --argjson id "$PLACE_ID" '{assetId:$id, assetType:"Place", published:true}')
  resp=$(call --max-time 300 -X PATCH "$API/assets/$PLACE_ID" \
    --form-string "request=$req" -F "fileContent=@build.rbxl;type=application/octet-stream")
  op=$(jq -er '.path | strings' <<<"$resp") || { echo "no operation path" >&2; exit 1; }
fi
[[ "$op" =~ ^operations/[A-Za-z0-9_-]+$ ]] || { echo "invalid operation path" >&2; exit 1; }
echo "operation: $op" >&2

deadline=$((SECONDS + ${POLL_SECONDS:-120}))
while (( SECONDS < deadline )); do
  if st=$(call --max-time 20 "$API/$op"); then
    if jq -e '.done == true' <<<"$st" >/dev/null; then
      jq -er --arg want "assets/$PLACE_ID" '
        select((.error // null) == null) | .response
        | select(.path == $want and .isPublished == true
                 and (.revisionId // "" | tostring) != "")
        | "published revision \(.revisionId)"' <<<"$st" \
        || { echo "publish failed: $st" >&2; exit 1; }
      exit 0
    fi
  fi
  sleep "${POLL_INTERVAL:-2}"
done
echo "timed out; rerun with OPERATION=$op" >&2
exit 2
```
If the upload itself times out, its outcome is unknown. Check the place's versions before uploading again. Confirm that real operation IDs match the character set above.

## Offline tests (test-publish.sh)
```bash
#!/usr/bin/env bash
set -u
script=$(realpath publish.sh); tmp=$(mktemp -d); trap 'rm -rf "$tmp"' EXIT
cat >"$tmp/curl" <<'EOF'
#!/usr/bin/env bash
cat >/dev/null
if [[ " $* " == *" PATCH "* ]]; then echo "$UPLOAD"; else echo "$STATUS"; fi
EOF
chmod +x "$tmp/curl"; touch "$tmp/build.rbxl"; cd "$tmp"
export PATH="$tmp:$PATH" ROBLOX_API_KEY=dummy PLACE_ID=123
run() { # run <expect pass|fail> <upload> <status>
  if UPLOAD=$2 STATUS=$3 bash "$script" >/dev/null 2>&1; then got=pass; else got=fail; fi
  [[ $got == "$1" ]] || { echo "expected $1 for $2 $3"; exit 1; }
}
ok='{"path":"operations/abc"}'
st() { echo "{\"done\":true,\"response\":{\"path\":\"assets/123\",\"revisionId\":\"7\",\"isPublished\":$1}}"; }
run pass "$ok" "$(st true)"
run fail "$ok" "$(st false)"
run fail '{"path":"operations/"}' "$(st true)"
echo "all tests passed"
```

## Failure cases
- 403/permission error: key lacks universe:publish or belongs to a group.
- Version saved but not live: published flag missing.
- Operation returns error: invalid file or wrong place id.

## Sources
- Roblox Creator Docs, Usage guide for place publishing: https://create.roblox.com/docs/cloud/guides/usage-place-publishing
- Roblox Creator Docs, API keys: https://create.roblox.com/docs/cloud/auth/api-keys
- Roblox Creator Docs, Fully managed Rojo: https://create.roblox.com/docs/projects/rojo/fully-managed
