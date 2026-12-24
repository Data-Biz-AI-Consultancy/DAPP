import type {SidebarsConfig} from '@docusaurus/plugin-content-docs';

const sidebars: SidebarsConfig = {
  docsSidebar: [
    'intro',
    'getting-started',
    {
      type: 'category',
      label: 'Features',
      collapsed: false,
      items: [
        'features/memories',
        'features/ai-first',
        'features/private-lake',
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
