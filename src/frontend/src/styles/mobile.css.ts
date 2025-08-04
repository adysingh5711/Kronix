import { style } from '@vanilla-extract/css';

export const mobileOptimized = style({
  '@media': {
    '(max-width: 768px)': {
      // Touch-friendly button sizing
      selectors: {
        '&[data-button="true"]': {
          minHeight: '44px',
          minWidth: '44px',
          fontSize: '16px', // Prevents zoom on iOS
        },
        '&[data-input="true"]': {
          fontSize: '16px', // Prevents zoom on iOS
          minHeight: '44px',
        },
        '&[data-card="true"]': {
          borderRadius: '12px',
          padding: '16px',
        }
      }
    }
  }
});

export const touchFeedback = style({
  '@media': {
    '(max-width: 768px)': {
      transition: 'all 0.2s ease',
      ':active': {
        transform: 'scale(0.98)',
        opacity: 0.8
      }
    }
  }
});

export const mobileScrollArea = style({
  '@media': {
    '(max-width: 768px)': {
      // Smooth scrolling on mobile
      WebkitOverflowScrolling: 'touch',
      scrollBehavior: 'smooth'
    }
  }
});

export const mobileSpacing = style({
  '@media': {
    '(max-width: 768px)': {
      padding: '12px',
      gap: '12px'
    },
    '(min-width: 769px)': {
      padding: '16px',
      gap: '16px'
    }
  }
});