---
title: Data
sidebar_label: Data
---

# Data

Data is the base of the DIKW pyramid. It is the [private lake](../private-lake.md): files and tables.

The lake itself is shipped. Reading those objects as the DIKW Data layer is planned NEXT with [DIKW](../dikw.md). It is not live.

Skill files are stored on the lake as objects. Skill content (`SKILL.md`) is [Knowledge](./knowledge.md), not Data.

Memories are not Data. Memories live at [Information](./information.md).

## What ships today

Callers keep using the shipped `/lake` routes to land, list, download, and query files and tables. Day-to-day queries stay on [private analytics](../private-analytics.md): lake plus DuckDB.

When DIKW ships, the Data view points at those lake objects. Lake objects stay Data.

## Related

- [Private lake](../private-lake.md)
- [Knowledge](./knowledge.md)
- [DIKW](../dikw.md)
- [Private brain](../private-brain.md)
- [Roadmap](../../roadmap.md)
