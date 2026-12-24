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
    'architecture',
    'api',
    'roadmap',
    'operators',
    'design',
  ],
};

export default sidebars;
