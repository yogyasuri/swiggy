// Entry point for the cinematic journey. The 3D code is only loaded when someone opens it.
import {page, html, current} from '../core.js';
page(/^#\/next(?:\/(\w+))?$/, async sec => {
  if (!document.querySelector('#jcss')) await new Promise(r => document.head.append(Object.assign(document.createElement('link'), {id: 'jcss', rel: 'stylesheet', href: 'css/journey.css', onload: r, onerror: r})));
  const d = await import('../journey/director.js');
  return {title: 'Swiggy Next', body: html`<h1 class="srx">Swiggy Next journey</h1>`, ready: () => { d.arrive(sec); }, leave: () => { if (!current().startsWith('#/next')) d.close(); }};
});
