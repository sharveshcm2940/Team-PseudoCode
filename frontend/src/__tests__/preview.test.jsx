import React from 'react';
import { render } from '@testing-library/react';
import PreviewFrame, { buildSrcDoc } from '../components/workspace/PreviewFrame';

describe('student code preview', () => {
  it('is sandboxed without same-origin access', () => {
    const { container } = render(<PreviewFrame files={{ html: '<p>hi</p>', css: '', js: '' }} runKey={1} />);
    const frame = container.querySelector('iframe');
    const sandbox = frame.getAttribute('sandbox');
    expect(sandbox).toBe('allow-scripts');
    expect(sandbox).not.toContain('allow-same-origin');
  });

  it('adds a CSP that blocks network access', () => {
    const doc = buildSrcDoc({ html: '<p>x</p>', css: '', js: '' });
    expect(doc).toMatch(/Content-Security-Policy/);
    expect(doc).toMatch(/default-src 'none'/);
    expect(doc).not.toMatch(/connect-src/);
  });

  it('cannot be broken out of with a closing script tag', () => {
    const doc = buildSrcDoc({ html: '<p>x</p>', css: '', js: "console.log('</script><img src=x onerror=1>')" });
    expect(doc.match(/<\/script>/g).length).toBe(2); // only our two script blocks close
  });

  it('accepts a full html document and keeps its body and styles', () => {
    const doc = buildSrcDoc({ html: '<html><head><style>p{color:red}</style></head><body><p id="a">A</p></body></html>', css: 'b{}', js: '' });
    expect(doc).toContain('<p id="a">A</p>');
    expect(doc).toContain('p{color:red}');
  });
});
