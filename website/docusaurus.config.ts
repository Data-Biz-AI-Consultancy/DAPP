import {themes as prismThemes} from 'prism-react-renderer';
import type {Config} from '@docusaurus/types';
import type * as Preset from '@docusaurus/preset-classic';

const config: Config = {
  title: 'DAPP (Data App)',
  tagline: 'DAPP is the private brain for any AI. Open source. Runs on your machine.',
  favicon: 'img/favicon.svg',

  future: {
    v4: true,
  },

  url: 'https://data-biz-ai-consultancy.github.io',
  baseUrl: '/DAPP/',
  organizationName: 'Data-Biz-AI-Consultancy',
  projectName: 'DAPP',
  trailingSlash: false,

  onBrokenLinks: 'throw',

  i18n: {
    defaultLocale: 'en',
    locales: ['en'],
  },

  headTags: [
    {
      tagName: 'link',
      attributes: {
        rel: 'icon',
        type: 'image/svg+xml',
        href: '/DAPP/img/favicon.svg',
      },
    },
    {
      tagName: 'link',
      attributes: {
        rel: 'icon',
        type: 'image/png',
        href: '/DAPP/img/favicon.png',
      },
    },
    {
      tagName: 'link',
      attributes: {
        rel: 'alternate icon',
        href: '/DAPP/img/favicon.ico',
      },
    },
  ],

  plugins: [
    [
      '@docusaurus/plugin-client-redirects',
      {
        redirects: [
          {
            to: '/docs/icp',
            from: ['/docs/intro', '/docs/usp'],
          },
          {
            to: '/docs/managed-analytics',
            from: ['/docs/features/managed-analytics', '/docs/dwh'],
          },
          {
            to: '/docs/getting-started',
            from: ['/docs/operators', '/docs/features/ai-first'],
          },
          {
            to: '/docs/icp',
            from: ['/docs/architecture'],
          },
        ],
      },
    ],
  ],

  presets: [
    [
      'classic',
      {
        docs: {
          sidebarPath: './sidebars.ts',
          routeBasePath: 'docs',
        },
        blog: false,
        theme: {
          customCss: './src/css/custom.css',
        },
      } satisfies Preset.Options,
    ],
  ],

  themeConfig: {
    image: 'img/dapp-face-hero.png',
    colorMode: {
      defaultMode: 'light',
      respectPrefersColorScheme: false,
    },
    navbar: {
      title: 'DAPP',
      logo: {
        alt: 'DAPP Face',
        src: 'img/dapp-face.svg',
      },
      items: [
        {
          type: 'docSidebar',
          sidebarId: 'docsSidebar',
          position: 'left',
          label: 'Docs',
        },
        {
          to: '/docs/getting-started',
          label: 'Get started',
          position: 'left',
        },
        {
          href: 'https://github.com/Data-Biz-AI-Consultancy/DAPP',
          label: 'GitHub',
          position: 'right',
        },
      ],
    },
    footer: {
      style: 'dark',
      links: [
        {
          title: 'Product',
          items: [
            {label: 'Who DAPP is for', to: '/docs/icp'},
            {label: 'Getting started', to: '/docs/getting-started'},
          ],
        },
        {
          title: 'Features',
          items: [
            {label: 'Private brain', to: '/docs/features/private-brain'},
            {label: 'Ontology', to: '/docs/features/ontology'},
            {label: 'DIKW', to: '/docs/features/dikw'},
            {label: 'Private lake', to: '/docs/features/private-lake'},
            {label: 'Artifacts', to: '/docs/features/artifacts'},
            {label: 'Private analytics', to: '/docs/features/private-analytics'},
            {label: 'DAPP Face', to: '/docs/features/dapp-face'},
            {label: 'Design', to: '/docs/design'},
          ],
        },
        {
          title: 'Integrations',
          items: [
            {label: 'Integrations', to: '/docs/integrations'},
            {label: 'Authentication', to: '/docs/authentication'},
            {label: 'API', to: '/docs/api'},
            {label: 'Managed analytics', to: '/docs/managed-analytics'},
            {label: 'MotherDuck', to: '/docs/motherduck'},
            {label: 'MCP', to: '/docs/mcp'},
          ],
        },
        {
          title: 'Roadmap & changelog',
          items: [
            {label: 'Roadmap', to: '/docs/roadmap'},
            {label: 'Changelog', to: '/docs/changelog'},
          ],
        },
        {
          title: 'More',
          items: [
            {
              label: 'GitHub',
              href: 'https://github.com/Data-Biz-AI-Consultancy/DAPP',
            },
          ],
        },
      ],
      copyright: `Copyright © ${new Date().getFullYear()} Data-Biz-AI-Consultancy. MIT.`,
    },
    prism: {
      theme: prismThemes.github,
      darkTheme: prismThemes.github,
    },
  } satisfies Preset.ThemeConfig,
};

export default config;
