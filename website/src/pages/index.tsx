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
    body: 'Teach a memory once. Any AI can recall it on your machine, with skills, soul, and state beside it.',
    to: '/docs/features/memories',
    cta: 'See the brain',
  },
  {
    title: 'Private lake',
    status: 'Shipped',
    body: 'Files, tables, and skills the brain can see. Your storage, your queries, your machine.',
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
    title: 'Optional MotherDuck',
    status: 'Shipped',
    body: 'Plug in managed warehouse scale when a job needs it. Results come home to the lake.',
    to: '/docs/features/motherduck',
    cta: 'Optional warehouse',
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
            For open-source builders running Hermes, and for Claude, who want
            that AI to remember, and to see files, on a machine they control.
          </p>
          <ol className="dapp-loop">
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
      <main className="dapp-cards">
        <div className="container">
          <Heading as="h2">What you get</Heading>
          <p className={styles.lead}>
            A private brain. A lake that multiplies it. Face when you want a
            human window. MotherDuck when a warehouse job needs the attach.
          </p>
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
