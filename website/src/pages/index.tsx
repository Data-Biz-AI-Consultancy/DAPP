import type {ReactNode} from 'react';
import Link from '@docusaurus/Link';
import Layout from '@theme/Layout';
import useBaseUrl from '@docusaurus/useBaseUrl';
import Heading from '@theme/Heading';

import styles from './index.module.css';

const ONE_LINER =
  'DAPP is the private brain for any AI. Open source. Runs on your machine.';

type Card = {
  title: string;
  status: 'Shipped' | 'Planned';
  body: string;
  to: string;
  cta: string;
};

const CARDS: Card[] = [
  {
    title: 'Private brain',
    status: 'Shipped',
    body: 'Memories on pgvector, plus skills, soul, and state. Teach a fact once. Any AI can recall it on your machine.',
    to: '/docs/features/memories',
    cta: 'Brain docs',
  },
  {
    title: 'Private lake',
    status: 'Shipped',
    body: 'Files, tables, and skills the brain can see. SeaweedFS locally, or R2 / S3. DuckDB queries stay on the lake you own.',
    to: '/docs/features/private-lake',
    cta: 'Lake docs',
  },
  {
    title: 'DAPP Face',
    status: 'Planned',
    body: 'The human window over the same authenticated API. HTTP is the caller surface until Face ships.',
    to: '/docs/roadmap',
    cta: 'Roadmap',
  },
  {
    title: 'Optional MotherDuck',
    status: 'Shipped',
    body: 'Plug in managed warehouse scale when you want it. Offload lands results back on the private lake.',
    to: '/docs/features/motherduck',
    cta: 'DWH docs',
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
            <Link className="button button--secondary button--lg" to="/docs/icp">
              Who it is for
            </Link>
            <Link className="button button--secondary button--lg" to="/docs/usp">
              Why DAPP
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
