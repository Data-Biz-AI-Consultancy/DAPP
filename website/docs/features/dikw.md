---
title: DIKW
sidebar_label: DIKW
---

# DIKW

DIKW is the planned Private Brain refinement ladder: Data, Information, Knowledge, and Wisdom.

This work is **NEXT** on the [roadmap](../roadmap.md). It is not live. The private lake, pgvector memories, skills, and ontology ship today. Naming those homes as DIKW layers, writing derived records, and showing Face DIKW layers wait for this NEXT ship.

## The pyramid

Wisdom sits at the top. Data is the base. [Data](./dikw/data.md) is the [private lake](./private-lake.md): files and tables. Skill files are stored on the lake as objects; skill content is [Knowledge](./dikw/knowledge.md). [Information](./dikw/information.md) is memories. Knowledge is skills (`SKILL.md`), [ontology](./ontology.md), and the knowledge graph. [Wisdom](./dikw/wisdom.md) is curated Knowledge. Soul stays identity, not Wisdom. Source rows stay at their original level.

<figure className="dikw-pyramid">
  <figcaption className="dikw-pyramid__caption">
    <span className="chip chip--planned">Planned NEXT</span>
    DIKW pyramid. Wisdom at the top. Data at the base. This ladder is not live.
  </figcaption>
  <ol className="dikw-pyramid__layers">
    <li className="dikw-pyramid__layer dikw-pyramid__layer--wisdom">
      <span className="dikw-pyramid__name">Wisdom</span>
      <span className="dikw-pyramid__note">Curated Knowledge. Soul stays identity, not Wisdom. Planned NEXT.</span>
    </li>
    <li className="dikw-pyramid__layer dikw-pyramid__layer--knowledge">
      <span className="dikw-pyramid__name">Knowledge</span>
      <span className="dikw-pyramid__note">Skills, ontology, and the knowledge graph. Skills and ontology ship today.</span>
    </li>
    <li className="dikw-pyramid__layer dikw-pyramid__layer--information">
      <span className="dikw-pyramid__name">Information</span>
      <span className="dikw-pyramid__note">Memories. pgvector memories ship today.</span>
    </li>
    <li className="dikw-pyramid__layer dikw-pyramid__layer--data">
      <span className="dikw-pyramid__name">Data</span>
      <span className="dikw-pyramid__note">Private lake files and tables. Skill files sit here as objects.</span>
    </li>
  </ol>
</figure>

| Level | Meaning |
|-------|---------|
| [Data](./dikw/data.md) | Private lake files and tables; skill files are stored as lake objects |
| [Information](./dikw/information.md) | Memories (pgvector) |
| [Knowledge](./dikw/knowledge.md) | Skills (`SKILL.md`), ontology, and the knowledge graph |
| [Wisdom](./dikw/wisdom.md) | Curated Knowledge; Soul stays identity, not Wisdom |

## How the levels sit today

- The [private lake](./private-lake.md) is shipped. Reading files and tables as the DIKW Data layer is planned NEXT.
- Memories on `/memory` are shipped. Reading them as Information is planned NEXT.
- Skills and [ontology](./ontology.md) are shipped. They are the current homes of Knowledge. Ontology stays a separate organizer from CoALA `taxonomy` and planned hierarchical taxonomy.
- The knowledge graph as a DIKW Knowledge view, derived Information, Knowledge, and Wisdom records, and Face DIKW layers stay planned NEXT.

## Planned rules

- Data is the private lake. Information is memories. Knowledge is skills, ontology, and the knowledge graph. Wisdom is curated Knowledge.
- Higher levels cite their sources. Source rows stay at their original level.
- CoALA `taxonomy`, `category`, `ontology_concepts`, and planned hierarchical taxonomy stay separate organizers.
- Soul stays identity on `/config/soul`. Wisdom is curated Knowledge.

There is no DIKW HTTP surface yet. Face DIKW layers wait for this NEXT ship.

## Related

- [Private brain](./private-brain.md)
- [Private lake](./private-lake.md)
- [Ontology](./ontology.md)
- [DAPP Face](./dapp-face.md)
- [Roadmap](../roadmap.md)
