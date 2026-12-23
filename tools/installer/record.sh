# record.sh — .omd/omd-skills.lock JSONL + staging tree I/O (research R5).
# shellcheck shell=bash
# Physical format: specs/001-multi-agent-installer/contracts/install-record.md.

# LOCK_FILE/STAGE_DIR are set by install.sh from OMD_DIR before sourcing.

# Globals set by record_load:
LOCK_LINES=()   # raw JSONL lines
LOCK_PATHS=()   # parallel: path per line

record_load() {
  LOCK_LINES=(); LOCK_PATHS=()
  [ -f "$LOCK_FILE" ] || return 0
  local line
  while IFS= read -r line || [ -n "$line" ]; do
    [ -n "$line" ] || continue
    lock_is_malformed "$line" || \
      die "install record $LOCK_FILE contains a malformed line; repair or remove it and re-run" 4
    LOCK_LINES+=("$line")
    LOCK_PATHS+=("$(lock_field_str "$line" path)")
  done < "$LOCK_FILE"
}

record_find_line() { # $1 = path -> echo line, rc1 absent
  local i
  i="$(idx_of "$1" "${LOCK_PATHS[@]+"${LOCK_PATHS[@]}"}")" || return 1
  [ "$i" = "4294967295" ] && return 1
  printf '%s\n' "${LOCK_LINES[$i]}"
}

record_has() { record_find_line "$1" >/dev/null; }

# --- entry emitters ------------------------------------------------------
record_json_skill() { # path agents_csv source mode hash created
  printf '{"v":1,"type":"skill","path":"%s","agents":[%s],"source":"%s","mode":"%s","content_hash":"%s","created":%s,"ts":"%s"}\n' \
    "$(json_str "$1")" "$(record_json_agents "$2")" "$(json_str "$3")" "$4" "$5" "$6" "$(now_iso)"
}
record_json_instruction_file() { # path agents_csv source format hash created
  printf '{"v":1,"type":"instruction-file","path":"%s","agents":[%s],"source":"%s","format":"%s","mode":"copy","content_hash":"%s","created":%s,"ts":"%s"}\n' \
    "$(json_str "$1")" "$(record_json_agents "$2")" "$(json_str "$3")" "$4" "$5" "$6" "$(now_iso)"
}
record_json_rules_block() { # path agents_csv source_json block_hash preimage created
  printf '{"v":1,"type":"rules-block","path":"%s","agents":[%s],"source":%s,"block_hash":"%s","preimage_hash":"%s","created":%s,"ts":"%s"}\n' \
    "$(json_str "$1")" "$(record_json_agents "$2")" "$3" "$4" "$5" "$6" "$(now_iso)"
}
record_json_agents() { # "a,b" -> "\"a\",\"b\"" (validated ids only, no escaping needed)
  printf '%s' "$1" | sed -e 's/^/"/' -e 's/,/","/g' -e 's/$/"/'
}

# --- locking & commit ------------------------------------------------------
# Move the staging tree before the record so an interrupted migration can resume.
lock_migrate_legacy_directory() {
  local old_dir="$1" old_record old_stage line
  [ -e "$old_dir/omd-skills.lock" ] || [ -L "$old_dir/omd-skills.lock" ] || \
    [ -e "$old_dir/genesis.lock" ] || [ -L "$old_dir/genesis.lock" ] || return 0
  [ ! -L "$old_dir" ] || die "$old_dir is a symlink; refusing to migrate it" 3

  old_record="$old_dir/omd-skills.lock"
  if [ ! -e "$old_record" ] && [ ! -L "$old_record" ]; then
    old_record="$old_dir/genesis.lock"
  fi
  old_stage="$old_record.d"
  [ -f "$old_record" ] && [ ! -L "$old_record" ] || \
    die "$old_record is not a regular install record; refusing to migrate it" 3
  while IFS= read -r line || [ -n "$line" ]; do
    [ -n "$line" ] || continue
    lock_is_malformed "$line" || die "$old_record contains a malformed install record" 4
  done < "$old_record"

  if [ -e "$LOCK_FILE" ] || [ -L "$LOCK_FILE" ] || \
     [ -e "$OMD_DIR/genesis.lock" ] || [ -L "$OMD_DIR/genesis.lock" ]; then
    die "install records exist in both $old_dir and $OMD_DIR; resolve the conflict before retrying" 3
  fi
  [ ! -L "$old_stage" ] && [ ! -L "$STAGE_DIR" ] || \
    die "staging tree is a symlink; refusing to migrate $old_dir" 3
  mkdir -p "$OMD_DIR" || die "cannot create $OMD_DIR" 4
  if [ -e "$old_stage" ]; then
    [ -d "$old_stage" ] && [ ! -e "$STAGE_DIR" ] || \
      die "cannot migrate staging tree $old_stage to $STAGE_DIR" 3
    mv -- "$old_stage" "$STAGE_DIR" || die "cannot migrate staging tree $old_stage" 4
  fi
  mv -- "$old_record" "$LOCK_FILE" || die "cannot migrate install record $old_record" 4
  rmdir -- "$old_dir" 2>/dev/null || true
  warn "migrated the previous install record from $old_dir"
}

# One-time, one-way rename of pre-rename state names onto the current ones.
# Legacy paths are recognized only here; nothing new is ever written under the
# old names. Content is untouched, so recorded hashes stay valid.
lock_migrate_legacy() {
  local llock="$OMD_DIR/genesis.lock" lstage="$OMD_DIR/genesis.lock.d" moved=0
  if [ -e "$llock" ]; then
    if [ -e "$LOCK_FILE" ]; then
      warn "both a legacy and a current install record exist; using $LOCK_FILE and leaving the legacy record untouched"
    elif [ -s "$llock" ] && ! head -n 1 -- "$llock" | grep -Fq '{"v":1,"type":'; then
      die "$llock is not an install record of this format; refusing to manage it" 3
    else
      mv -- "$llock" "$LOCK_FILE" || die "cannot migrate the legacy install record to $LOCK_FILE" 4
      moved=1
    fi
  fi
  # The staging tree moves only together with its record; an orphaned legacy
  # staging dir is left as found (it belongs to an install we are not adopting).
  if [ "$moved" = 1 ] && [ -d "$lstage" ]; then
    if [ -e "$STAGE_DIR" ]; then
      warn "both a legacy and a current staging tree exist; using $STAGE_DIR and leaving the legacy tree untouched"
    else
      mv -- "$lstage" "$STAGE_DIR" || die "cannot migrate the legacy staging tree to $STAGE_DIR" 4
    fi
  fi
  [ "$moved" = 1 ] && warn "migrated the previous install record to $(basename "$LOCK_FILE")"
  return 0
}

lock_refuse_foreign() { # .omd exists but is not ours => never touched
  [ ! -L "$OMD_DIR" ] || die "$OMD_DIR is a symlink; refusing to manage it" 3
  [ -e "$OMD_DIR" ] || return 0
  [ -f "$LOCK_FILE" ] && return 0
  # No lock yet: tolerate an empty dir or our own staging skeleton (either
  # generation of the staging directory name, so a legacy install can migrate).
  local entry base ok=1
  for entry in "$OMD_DIR"/* "$OMD_DIR"/.[!.]* "$OMD_DIR"/..?*; do
    [ -e "$entry" ] || continue            # unmatched glob literal
    base="$(basename "$entry")"
    case "$base" in
      omd-skills.lock.d|omd-skills.lock.tmp.*|genesis.lock.d) continue ;;
      sessions) [ -d "$entry" ] && [ ! -L "$entry" ] && continue ;;
      genesis.lock) continue ;;            # pending migration
    esac
    ok=0
  done
  [ "$ok" = 1 ] && return 0
  die "$OMD_DIR exists and was not created by this installer; refusing to manage it" 3
}

lock_commit() { # $1 = newline-separated lines file; atomic temp+mv
  mkdir -p "$OMD_DIR" "$STAGE_DIR"
  local tmp="$LOCK_FILE.tmp.$$"
  sort "$1" > "$tmp"   # deterministic order for byte-compare parity tests (SC-005); ts differs by design
  mv -f "$tmp" "$LOCK_FILE"
}

lock_teardown() { # remove state dir entirely when empty
  if [ ! -s "$LOCK_FILE" ] || [ ! -f "$LOCK_FILE" ]; then
    [ -f "$LOCK_FILE" ] && [ -s "$LOCK_FILE" ] && return 0
    rm -f -- "$LOCK_FILE"
    rm -Rf -- "$STAGE_DIR"
    rmdir "$OMD_DIR" 2>/dev/null || true
  fi
}

# --- staging ----------------------------------------------------------------
stage_clear_skill() { rm -Rf "$STAGE_DIR/skills/$1"; }

stage_sync_skill() { # $1 = skill name, $2 = source dir (copy, minus caches)
  local dest="$STAGE_DIR/skills/$1"
  rm -Rf "$dest"
  mkdir -p "$dest"
  cp -pR "$2/." "$dest/"
  prune_caches "$dest"
}

stage_file() { # $1 = staged relative name under instructions/, $2 = src file
  mkdir -p "$STAGE_DIR/instructions"
  cp -f "$2" "$STAGE_DIR/instructions/$1"
}

unstage_file_like() { # remove one staged thing, best effort
  rm -f "$STAGE_DIR/$1" 2>/dev/null || true
}

staged_skill_path() { printf '%s\n' "$STAGE_DIR/skills/$1"; }
