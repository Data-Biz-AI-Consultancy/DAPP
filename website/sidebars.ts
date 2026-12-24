import type {SidebarsConfig} from '@docusaurus/plugin-content-docs';

const sidebars: SidebarsConfig = {
  docsSidebar: [
    'intro',
    'icp',
    'usp',
    'getting-started',
    {
      type: 'category',
      label: 'Features',
      collapsed: false,
      items: [
        'features/memories',
        'features/private-lake',
        'features/ai-first',
        'features/motherduck',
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
