import type {SidebarsConfig} from '@docusaurus/plugin-content-docs';

const sidebars: SidebarsConfig = {
  docsSidebar: [
    'intro',
    'icp',
    'usp',
    'getting-started',
    'features/ai-first',
    {
      type: 'category',
      label: 'Features',
      collapsed: false,
      items: [
        'features/private-brain',
        'features/ontology',
        'features/private-lake',
        'features/private-analytics',
        'features/dapp-face',
        'features/managed-analytics',
      ],
    },
    'roadmap',
    'changelog',
    'design',
    {
      type: 'category',
      label: 'Technical',
      collapsed: true,
      items: ['architecture', 'api', 'operators'],
    },
  ],
};

export default sidebars;
