import React from 'react';
import { render, screen } from '@testing-library/react';
import RichText from '../components/ui/RichText';

describe('RichText', () => {
  it('renders inline code and fenced blocks', () => {
    const { container } = render(<RichText text={'Use `textContent`.\n\n```js\nlet x = 1;\n```'} />);
    expect(screen.getByText('textContent').tagName).toBe('CODE');
    expect(container.querySelector('pre code').textContent).toContain('let x = 1;');
  });

  it('never turns learner or content markup into real elements', () => {
    const { container } = render(<RichText text={'<img src=x onerror=alert(1)> and <script>alert(2)</script>'} />);
    expect(container.querySelector('img')).toBeNull();
    expect(container.querySelector('script')).toBeNull();
    expect(container.textContent).toContain('<img src=x onerror=alert(1)>');
  });
});
