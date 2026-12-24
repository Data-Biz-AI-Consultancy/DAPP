import type {ReactNode} from 'react';
import Link from '@docusaurus/Link';
import Layout from '@theme/Layout';
import useBaseUrl from '@docusaurus/useBaseUrl';
import Heading from '@theme/Heading';

import styles from './index.module.css';

const ONE_LINER =
  'DAPP (Data App) is the one stop shop solution for all your modern AI & data needs. Open source and privately hostable.';

type Card = {
  title: string;
  status: 'Shipped' | 'Planned';
  body: string;
  to: string;
  cta: string;
};

const CARDS: Card[] = [
  {
    title: 'pgvector memories',
    status: 'Shipped',
    body: 'Hermes memories live on dedicated pgvector Postgres. Ingest, cosine search, and export over authenticated HTTP.',
    to: '/docs/features/memories',
    cta: 'Memory docs',
  },
  {
    title: 'Private lake',
    status: 'Shipped',
    body: 'SeaweedFS locally, or R2 / S3. Sensitive landing, DuckDB queries, and Hermes skills, state, soul, and backups.',
    to: '/docs/features/private-lake',
    cta: 'Lake docs',
  },
  {
    title: 'MotherDuck OLAP',
    status: 'Shipped',
    body: 'Default analytics control plane: ingest, transform, and offload to the lake through /run/*.',
    to: '/docs/features/motherduck',
    cta: 'OLAP docs',
  },
  {
    title: 'DAPP Face UI',
    status: 'Planned',
    body: 'A mascot-forward UI for operators and agents. HTTP APIs stay the product surface until Face ships.',
    to: '/docs/roadmap',
    cta: 'Roadmap',
  },
];

const FACES: {label: string; src: string}[] = [
  {label: 'Primary', src: '/img/dapp-face.svg'},
  {label: 'Happy', src: '/img/dapp-face/happy.svg'},
  {label: 'Unimpressed', src: '/img/dapp-face/unimpressed.svg'},
  {label: 'Yell', src: '/img/dapp-face/yell.svg'},
  {label: 'Sleepy', src: '/img/dapp-face/sleepy.svg'},
  {label: 'Smug', src: '/img/dapp-face/smug.svg'},
  {label: 'Troll', src: '/img/dapp-face/troll.svg'},
  {label: 'Lol', src: '/img/dapp-face/lol.svg'},
];

function HomepageHeader() {
  const heroSvg = useBaseUrl('/img/dapp-face.svg');
  const heroPng = useBaseUrl('/img/dapp-face.png');
  return (
    <header className="dapp-hero">
      <div className="container dapp-hero__grid">
        <div>
          <Heading as="h1">DAPP (Data App)</Heading>
          <p>{ONE_LINER}</p>
          <div className="dapp-hero__actions">
            <Link className="button button--primary button--lg" to="/docs/intro">
              Read the docs
            </Link>
            <Link
              className="button button--secondary button--lg"
              to="/docs/getting-started">
              Get started
            </Link>
          </div>
        </div>
        <picture>
          <source srcSet={heroSvg} type="image/svg+xml" />
          <img
            className="dapp-hero__mascot"
            src={heroPng}
            alt="DAPP Face mascot"
          />
        </picture>
      </div>
    </header>
  );
}

function FaceTile({label, src}: {label: string; src: string}) {
  const href = useBaseUrl(src);
  return (
    <li>
      <img src={href} alt={`${label} DAPP Face`} />
      <span>{label}</span>
    </li>
  );
}

function FaceGallery() {
  return (
    <section className="dapp-gallery">
      <div className="container">
        <Heading as="h2">DAPP Face</Heading>
        <p>Primary mark, then a few moods. The docs stay readable either way.</p>
        <ul className="dapp-gallery__list">
          {FACES.map((face) => (
            <FaceTile key={face.label} label={face.label} src={face.src} />
          ))}
        </ul>
        <Link to="/docs/design">Design notes</Link>
      </div>
    </section>
  );
}

export default function Home(): ReactNode {
  return (
    <Layout title="DAPP (Data App)" description={ONE_LINER}>
      <HomepageHeader />
      <FaceGallery />
      <main className="dapp-cards">
        <div className="container">
          <div className={`row ${styles.cards}`}>
            {CARDS.map((card) => (
              <div key={card.title} className="col col--3 margin-bottom--lg">
                <article className="dapp-card">
                  <h3>
                    {card.title}
                    <span
                      className={`chip ${
                        card.status === 'Shipped'
                          ? 'chip--shipped'
                          : 'chip--planned'
                      }`}>
                      {card.status}
                    </span>
                  </h3>
                  <p>{card.body}</p>
                  <Link to={card.to}>{card.cta}</Link>
                </article>
              </div>
            ))}
          </div>
        </div>
      </main>
    </Layout>
  );
}
