'use client';

import { useState, type HTMLAttributes, type ReactNode } from 'react';
import { cn } from '@/lib/utils';

export interface TooltipProps extends HTMLAttributes<HTMLSpanElement> {
  content: ReactNode;
  side?: 'top' | 'bottom' | 'left' | 'right';
  children: ReactNode;
}

/**
 * CSS-basiertes Tooltip — ausreichend für V1.
 * Für Accessibility (keyboard focus) wäre Radix-Tooltip wünschenswert.
 */
export function Tooltip({ content, side = 'top', children, className, ...props }: TooltipProps) {
  const [visible, setVisible] = useState(false);

  const sideClasses: Record<NonNullable<TooltipProps['side']>, string> = {
    top: 'bottom-full left-1/2 -translate-x-1/2 mb-2',
    bottom: 'top-full left-1/2 -translate-x-1/2 mt-2',
    left: 'right-full top-1/2 -translate-y-1/2 mr-2',
    right: 'left-full top-1/2 -translate-y-1/2 ml-2',
  };

  return (
    <span
      className={cn('relative inline-flex', className)}
      onMouseEnter={() => setVisible(true)}
      onMouseLeave={() => setVisible(false)}
      onFocus={() => setVisible(true)}
      onBlur={() => setVisible(false)}
      {...props}
    >
      {children}
      {visible && (
        <span
          role="tooltip"
          className={cn(
            'absolute z-50 px-2 py-1 rounded-md text-xs whitespace-nowrap shadow-lg',
            'bg-bg-overlay border border-border-default text-text-primary',
            sideClasses[side],
          )}
        >
          {content}
        </span>
      )}
    </span>
  );
}
