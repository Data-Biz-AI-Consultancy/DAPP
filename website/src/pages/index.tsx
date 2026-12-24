import type {ReactNode} from 'react';
import Link from '@docusaurus/Link';
import Layout from '@theme/Layout';
import useBaseUrl from '@docusaurus/useBaseUrl';
import Heading from '@theme/Heading';

import styles from './index.module.css';

const ONE_LINER =
  'DAPP is the private brain for any AI. Open source. Runs on your machine.';

const GITHUB = 'https://github.com/Data-Biz-AI-Consultancy/DAPP';

type Card = {
  title: string;
  status: 'Shipped' | 'Planned';
  kicker?: string;
  body: string;
  to: string;
  cta: string;
};

const LOOP: {step: string; title: string; body: string}[] = [
  {
    step: '1',
    title: 'Compose up',
    body: 'Start the private brain and lake on your machine with Docker Compose.',
  },
  {
    step: '2',
    title: 'Attach an AI',
    body: 'Give Hermes, Claude, or any HTTP client your DAPP_API_KEY. The model you already use can remember.',
  },
  {
    step: '3',
    title: 'Remember and query',
    body: 'Teach a fact. Drop a private file. The brain recalls it and reads what lives on the lake.',
  },
];

const CARDS: Card[] = [
  {
    title: 'Private brain',
    status: 'Shipped',
    kicker: 'Killer feature',
    body: 'Teach a memory once. Any AI can recall it on your machine, with skills, soul, and state beside it. Hermes and Claude are first-class. Then Codex and other HTTP callers.',
    to: '/docs/features/memories',
    cta: 'See the brain',
  },
  {
    title: 'Private lake',
    status: 'Shipped',
    kicker: 'Value multiplier',
    body: 'Files, tables, and skills the brain can see. Your storage, your queries, your machine. This is what makes the brain useful on real work.',
    to: '/docs/features/private-lake',
    cta: 'See the lake',
  },
  {
    title: 'DAPP Face',
    status: 'Planned',
    body: 'The human window over the same authenticated API. HTTP is how you attach today.',
    to: '/docs/roadmap',
    cta: 'Roadmap',
  },
  {
    title: 'Managed analytics, when you need scale',
    status: 'Shipped',
    body: 'Day-to-day work stays on the lake plus DuckDB. Attach managed analytics when a job needs scale. Results come home to the lake.',
    to: '/docs/features/motherduck',
    cta: 'Managed analytics',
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
          <div className="dapp-hero__kicker">DAPP (Data App)</div>
          <Heading as="h1">{ONE_LINER}</Heading>
          <p className="dapp-hero__who">
            Give Hermes, Claude, or any AI a private brain. The lake multiplies
            that brain with files, tables, and skills you own.
          </p>
          <ul className="dapp-hero__highlights">
            <li>
              <strong>Private brain</strong>
              <span>Killer feature</span>
            </li>
            <li>
              <strong>Private lake</strong>
              <span>Value multiplier</span>
            </li>
            <li>
              <strong>DAPP Face</strong>
              <span>Planned</span>
            </li>
            <li>
              <strong>Managed analytics</strong>
              <span>When you need scale</span>
            </li>
          </ul>
          <div className="dapp-hero__actions">
            <Link
              className="button button--primary button--lg"
              to="/docs/getting-started">
              Get started
            </Link>
            <Link className="button button--secondary button--lg" href={GITHUB}>
              GitHub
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

function FeatureCards() {
  return (
    <main className="dapp-cards">
      <div className="container">
        <Heading as="h2">Killer features</Heading>
        <p className={styles.lead}>
          The private brain is the product. The lake is what makes it useful.
          Face stays planned. Managed analytics is optional, when you need
          scale.
        </p>
        <div className={`row ${styles.cards}`}>
          {CARDS.map((card) => (
            <div
              key={card.title}
              className="col col--6 margin-bottom--lg">
              <article
                className={`dapp-card${card.kicker ? ' dapp-card--lead' : ''}`}>
                {card.kicker ? (
                  <span className="dapp-card__kicker">{card.kicker}</span>
                ) : null}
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
  );
}

function LoopSection() {
  return (
    <section className="dapp-loop-section">
      <div className="container">
        <Heading as="h2">The 60-second loop</Heading>
        <ol className="dapp-loop dapp-loop--row">
          {LOOP.map((item) => (
            <li key={item.step}>
              <span className="dapp-loop__step">{item.step}</span>
              <div>
                <strong>{item.title}</strong>
                <p>{item.body}</p>
              </div>
            </li>
          ))}
        </ol>
      </div>
    </section>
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
        <Heading as="h2">Meet DAPP Face</Heading>
        <p>
          Primary mark, then a few moods. The mascot is live. The Face UI is
          planned.
        </p>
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
    <Layout title="Private brain for any AI" description={ONE_LINER}>
      <HomepageHeader />
      <FeatureCards />
      <LoopSection />
      <FaceGallery />
      <section className="dapp-close">
        <div className="container">
          <Heading as="h2">Run it on your machine</Heading>
          <p>
            Open source. Compose the stack. Attach the AI you already use.{' '}
            <Link to="/docs/icp">Who it is for</Link>
            {' · '}
            <Link to="/docs/usp">Why DAPP</Link>
            {' · '}
            <Link to="/docs/intro">The story</Link>
          </p>
          <div className="dapp-hero__actions">
            <Link
              className="button button--primary button--lg"
              to="/docs/getting-started">
              Get started
            </Link>
            <Link className="button button--secondary button--lg" href={GITHUB}>
              GitHub
            </Link>
          </div>
        </div>
      </section>
    </Layout>
  );
}
