# 0.1.0 (2026-12-24)


### Bug Fixes

* cut patch release for Actions-secrets self-hosted deploy ([e4c68f7](https://github.com/Data-Biz-AI-Consultancy/DAPP/commit/e4c68f7070101ddbf26cbcabd7d7d5936c6c985f)), closes [#14](https://github.com/Data-Biz-AI-Consultancy/DAPP/issues/14)
* escape % in VectorDB bootstrap SQL for psycopg2 ([433bd45](https://github.com/Data-Biz-AI-Consultancy/DAPP/commit/433bd455bc098bd777ec94714a067c3f67e6a8bf))
* keep public schema during Alembic VectorDB bootstrap ([00d473b](https://github.com/Data-Biz-AI-Consultancy/DAPP/commit/00d473b4fd862bbcc8df9945a82aa27396d89bd1))
* pass Buffer/Zernio/LinkedIn keys into production dapp-api ([77d3cd2](https://github.com/Data-Biz-AI-Consultancy/DAPP/commit/77d3cd2ac7d9123177b6f4a7f26dd111b87512bc))
* publish the first production release as 0.1.0 ([e36409d](https://github.com/Data-Biz-AI-Consultancy/DAPP/commit/e36409dce7e4dc299db89125707bfa32e73faca7))
* **release:** create memories DB before VectorDB migrate ([0aef896](https://github.com/Data-Biz-AI-Consultancy/DAPP/commit/0aef896cd5b4740c11543875de41eae5984a2213))
* **release:** refresh Postgres collation before creating memories ([486ff03](https://github.com/Data-Biz-AI-Consultancy/DAPP/commit/486ff0373b89d139415a6ade2c6d7c7812aaa24c))
* restore ICP, USP, and DESIGN to the repository root ([8983e22](https://github.com/Data-Biz-AI-Consultancy/DAPP/commit/8983e22b1dcf53bfad73e8dbe0a51d7ce14d156e))
* run VectorDB bootstrap SQL through sqlalchemy.text ([8f22dda](https://github.com/Data-Biz-AI-Consultancy/DAPP/commit/8f22dda2cd0fff025af98590a0f2f9e132c68c1e))
* set PYTHONPATH so VectorDB migrate.sh finds db_url ([db83251](https://github.com/Data-Biz-AI-Consultancy/DAPP/commit/db83251deb01e2080c9312890b2b35a94e36b97b))
* store alembic_version in extensions schema ([596029b](https://github.com/Data-Biz-AI-Consultancy/DAPP/commit/596029b37d1e9033e05defd862ac9611734c9b31))
* sync uv.lock project version to 0.1.0 ([3ce87b8](https://github.com/Data-Biz-AI-Consultancy/DAPP/commit/3ce87b87c9c0b9c6e63dfba736a0ffade86a48f0))
* use OrganizationId type for Buffer channels GraphQL ([0bf52da](https://github.com/Data-Biz-AI-Consultancy/DAPP/commit/0bf52dac7cc7a04d5f578c7dfefe43cb8a34b8fc))


### Features

* Add Buffer and Zernio API integration for data ingestion ([208af85](https://github.com/Data-Biz-AI-Consultancy/DAPP/commit/208af8515d2dac85261904878033d6c733475b8b))
* add local DuckDB UI sidecar for the private lake ([#17](https://github.com/Data-Biz-AI-Consultancy/DAPP/issues/17)) ([3fb7d89](https://github.com/Data-Biz-AI-Consultancy/DAPP/commit/3fb7d898f2b6cd16e46b67ccf55d6a9dda860c3b))
* enable first semantic production release ([ce619a8](https://github.com/Data-Biz-AI-Consultancy/DAPP/commit/ce619a8e15a6ca0b6299606c73ad7c02cb002e2e))
* Enhance LinkedIn and Eurostat data ingestion capabilities ([4101f79](https://github.com/Data-Biz-AI-Consultancy/DAPP/commit/4101f79f9eaaf44f9873f8e0f4d831af9756c798))
* release skills search, state KV, and self-hosted deploy ([67b8850](https://github.com/Data-Biz-AI-Consultancy/DAPP/commit/67b88503c1de3043a59bf60282950f5e6a723c70))
* replace MinIO lake with SeaweedFS and nest skills under hermes ([2ce08dd](https://github.com/Data-Biz-AI-Consultancy/DAPP/commit/2ce08dddc460d25ce156f20c04e1c600509b6a44))
* restore pgvector memories with a required ingest contract ([f8ea33e](https://github.com/Data-Biz-AI-Consultancy/DAPP/commit/f8ea33e49557828b665f77ba30e1af410b4006e7))

# Version reset to 0.1.0 (pre-1.0)

Published DAPP numbering is being reset to **0.1.0** because the product is still pre-1.0. Historical **1.x** notes below are kept as a record of what shipped under the previous tags (`v1.0.0` … `v1.4.0`). Those GitHub compare links refer to retired 1.x tags.

The next production Release publishes **v0.1.0**. After that, semantic-release increments from the latest `v0.*` git tag. Last-release detection uses git tags matching `vX.Y.Z`; it does not read `pyproject.toml`, this changelog, or GHCR. Core semantic-release uses `1.0.0` when no tag exists, and plugin `verifyRelease` cannot rewrite that value because semantic-release cloneDeep()s the plugin context. [`.github/semantic-release-pre1-run.cjs`](.github/semantic-release-pre1-run.cjs) sets the first version to `0.1.0`; [`.github/semantic-release-pre1.cjs`](.github/semantic-release-pre1.cjs) refuses any next version that is not the resolved `0.x` value. See [`.releaserc.json`](.releaserc.json).

# [1.4.0](https://github.com/Data-Biz-AI-Consultancy/DAPP/compare/v1.3.0...v1.4.0) (2026-12-23)


### Features

* add local DuckDB UI sidecar for the private lake ([#17](https://github.com/Data-Biz-AI-Consultancy/DAPP/issues/17)) ([3fb7d89](https://github.com/Data-Biz-AI-Consultancy/DAPP/commit/3fb7d898f2b6cd16e46b67ccf55d6a9dda860c3b))

# [1.3.0](https://github.com/Data-Biz-AI-Consultancy/DAPP/compare/v1.2.8...v1.3.0) (2026-12-13)


### Features

* replace MinIO lake with SeaweedFS and nest skills under hermes ([2ce08dd](https://github.com/Data-Biz-AI-Consultancy/DAPP/commit/2ce08dddc460d25ce156f20c04e1c600509b6a44))

## [1.2.8](https://github.com/Data-Biz-AI-Consultancy/DAPP/compare/v1.2.7...v1.2.8) (2026-12-13)


### Bug Fixes

* store alembic_version in extensions schema ([596029b](https://github.com/Data-Biz-AI-Consultancy/DAPP/commit/596029b37d1e9033e05defd862ac9611734c9b31))

## [1.2.7](https://github.com/Data-Biz-AI-Consultancy/DAPP/compare/v1.2.6...v1.2.7) (2026-12-13)


### Bug Fixes

* keep public schema during Alembic VectorDB bootstrap ([00d473b](https://github.com/Data-Biz-AI-Consultancy/DAPP/commit/00d473b4fd862bbcc8df9945a82aa27396d89bd1))

## [1.2.6](https://github.com/Data-Biz-AI-Consultancy/DAPP/compare/v1.2.5...v1.2.6) (2026-12-13)


### Bug Fixes

* run VectorDB bootstrap SQL through sqlalchemy.text ([8f22dda](https://github.com/Data-Biz-AI-Consultancy/DAPP/commit/8f22dda2cd0fff025af98590a0f2f9e132c68c1e))

## [1.2.5](https://github.com/Data-Biz-AI-Consultancy/DAPP/compare/v1.2.4...v1.2.5) (2026-12-13)


### Bug Fixes

* escape % in VectorDB bootstrap SQL for psycopg2 ([433bd45](https://github.com/Data-Biz-AI-Consultancy/DAPP/commit/433bd455bc098bd777ec94714a067c3f67e6a8bf))

## [1.2.4](https://github.com/Data-Biz-AI-Consultancy/DAPP/compare/v1.2.3...v1.2.4) (2026-12-12)


### Bug Fixes

* **release:** refresh Postgres collation before creating memories ([486ff03](https://github.com/Data-Biz-AI-Consultancy/DAPP/commit/486ff0373b89d139415a6ade2c6d7c7812aaa24c))

## [1.2.3](https://github.com/Data-Biz-AI-Consultancy/DAPP/compare/v1.2.2...v1.2.3) (2026-12-12)


### Bug Fixes

* **release:** create memories DB before VectorDB migrate ([0aef896](https://github.com/Data-Biz-AI-Consultancy/DAPP/commit/0aef896cd5b4740c11543875de41eae5984a2213))

## [1.2.2](https://github.com/Data-Biz-AI-Consultancy/DAPP/compare/v1.2.1...v1.2.2) (2026-12-12)


### Bug Fixes

* set PYTHONPATH so VectorDB migrate.sh finds db_url ([db83251](https://github.com/Data-Biz-AI-Consultancy/DAPP/commit/db83251deb01e2080c9312890b2b35a94e36b97b))

## [1.2.1](https://github.com/Data-Biz-AI-Consultancy/DAPP/compare/v1.2.0...v1.2.1) (2026-12-12)


### Bug Fixes

* cut patch release for Actions-secrets self-hosted deploy ([e4c68f7](https://github.com/Data-Biz-AI-Consultancy/DAPP/commit/e4c68f7070101ddbf26cbcabd7d7d5936c6c985f)), closes [#14](https://github.com/Data-Biz-AI-Consultancy/DAPP/issues/14)

# [1.2.0](https://github.com/Data-Biz-AI-Consultancy/DAPP/compare/v1.1.1...v1.2.0) (2026-12-12)


### Features

* release skills search, state KV, and self-hosted deploy ([67b8850](https://github.com/Data-Biz-AI-Consultancy/DAPP/commit/67b88503c1de3043a59bf60282950f5e6a723c70))

## [1.1.1](https://github.com/Data-Biz-AI-Consultancy/DAPP/compare/v1.1.0...v1.1.1) (2026-11-01)


### Bug Fixes

* pass Buffer/Zernio/LinkedIn keys into production dapp-api ([77d3cd2](https://github.com/Data-Biz-AI-Consultancy/DAPP/commit/77d3cd2ac7d9123177b6f4a7f26dd111b87512bc))
* use OrganizationId type for Buffer channels GraphQL ([0bf52da](https://github.com/Data-Biz-AI-Consultancy/DAPP/commit/0bf52dac7cc7a04d5f578c7dfefe43cb8a34b8fc))

# [1.1.0](https://github.com/Data-Biz-AI-Consultancy/DAPP/compare/v1.0.0...v1.1.0) (2026-11-01)


### Features

* Add Buffer and Zernio API integration for data ingestion ([208af85](https://github.com/Data-Biz-AI-Consultancy/DAPP/commit/208af8515d2dac85261904878033d6c733475b8b))
* Enhance LinkedIn and Eurostat data ingestion capabilities ([4101f79](https://github.com/Data-Biz-AI-Consultancy/DAPP/commit/4101f79f9eaaf44f9873f8e0f4d831af9756c798))

# 1.0.0 (2026-10-29)


### Features

* enable first semantic production release ([ce619a8](https://github.com/Data-Biz-AI-Consultancy/DAPP/commit/ce619a8e15a6ca0b6299606c73ad7c02cb002e2e))

# Changelog

All notable changes to this project will be documented in this file.

This file is updated by semantic-release on manual production releases. The current published line is pre-1.0 (`0.x`).
