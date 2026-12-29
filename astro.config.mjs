// @ts-check
import { defineConfig } from 'astro/config';
import tailwindcss from '@tailwindcss/vite';

export default defineConfig({
  site: 'https://pfabigan.de',
  trailingSlash: 'always',
  redirects: {
    '/genealogy': '/stammbaum/',
    '/genealogy/': '/stammbaum/',
  },
  build: { format: 'directory' },
  vite: {
    plugins: [tailwindcss()],
  },
});
