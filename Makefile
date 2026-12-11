# All documents to be used in spell check.
ALL_DOCS := $(shell find . -type f -name '*.md' -not -path './.github/*' -not -path './node_modules/*' | sort)

# This is needed to make the /repo paths below work in Windows Git Bash
export MSYS_NO_PATHCONV=1

define run-python-script
docker run --rm -v "${PWD}:/repo" -w /repo python:3-alpine sh -c \
	'python -m pip install -r scripts/$(1)/requirements.txt && python scripts/$(1)/$(1).py $(2)'
endef

.PHONY: generate
generate:
	$(call run-python-script,update-sig-tables)
	$(call run-python-script,update-community-members)
	$(call run-python-script,generate-sponsorship-ledger)

.PHONY: validate-sigs
validate-sigs:
	$(call run-python-script,validate-workstreams)

.PHONY: check-generate
check-generate:
	$(call run-python-script,update-sig-tables,--check)
	$(call run-python-script,update-community-members,--check)
	$(call run-python-script,generate-sponsorship-ledger,--check)

.PHONY: markdown-link-check
markdown-link-check:
	docker run --rm \
		--mount 'type=bind,source=$(PWD),target=/home/repo' \
		-e GITHUB_TOKEN \
		lycheeverse/lychee:sha-8222559@sha256:6f49010cc46543af3b765f19d5319c0cdd4e8415d7596e1b401d5b4cec29c799 \
		--config home/repo/.lychee.toml \
		--root-dir /home/repo \
		--verbose \
		home/repo

.PHONY: license-check
license-check:
	@licRes=$$(for f in $$(find . -type d -name '.venv' -prune -o \
	           -type f \( -iname '*.py' -o -iname '*.sh' \) \
	           ! -path '**/third_party/*' ! -path './.git/*' -print); do \
	           awk '/Copyright The OpenTelemetry Authors|generated|GENERATED/ && NR<=4 { found=1; next } END { if (!found) print FILENAME }' $$f; \
	   done); \
	   if [ -n "$${licRes}" ]; then \
	           echo "license header checking failed:"; echo "$${licRes}"; \
	           exit 1; \
	   fi
