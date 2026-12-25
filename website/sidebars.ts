import type {SidebarsConfig} from '@docusaurus/plugin-content-docs';

const sidebars: SidebarsConfig = {
  docsSidebar: [
    'icp',
    'getting-started',
    {
      type: 'category',
      label: 'Features',
      collapsed: false,
      items: [
        {
          type: 'category',
          label: 'Private brain',
          collapsed: false,
          link: {type: 'doc', id: 'features/private-brain'},
          items: [
            'features/ontology',
            {
              type: 'category',
              label: 'DIKW',
              collapsed: false,
              link: {type: 'doc', id: 'features/dikw'},
              items: [
                'features/dikw/data',
                'features/dikw/information',
                'features/dikw/knowledge',
                'features/dikw/wisdom',
              ],
            },
          ],
        },
        {
          type: 'category',
          label: 'Private lake',
          collapsed: false,
          link: {type: 'doc', id: 'features/private-lake'},
          items: ['features/artifacts'],
        },
        'features/private-analytics',
        {
          type: 'category',
          label: 'DAPP Face',
          collapsed: false,
          link: {type: 'doc', id: 'features/dapp-face'},
          items: ['design'],
        },
      ],
    },
    {
      type: 'category',
      label: 'Integrations',
      collapsed: false,
      link: {type: 'doc', id: 'integrations'},
      items: [
        'authentication',
        'api',
        {
          type: 'category',
          label: 'Managed analytics',
          collapsed: false,
          link: {type: 'doc', id: 'managed-analytics'},
          items: ['motherduck'],
        },
        'mcp',
      ],
    },
    {
      type: 'category',
      label: 'Roadmap & changelog',
      collapsed: false,
      items: ['roadmap', 'changelog'],
    },
  ],
};

export default sidebars;
