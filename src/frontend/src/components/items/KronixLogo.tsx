import { t } from '@lingui/core/macro';
import { ActionIcon } from '@mantine/core';
import { forwardRef } from 'react';
import { NavLink } from 'react-router-dom';

import KronixIcon from './kronix.svg';

export const KronixLogoHomeButton = forwardRef<HTMLDivElement>(
  (props, ref) => {
    return (
      <div ref={ref} {...props}>
        <NavLink to={'/'}>
          <ActionIcon size={28} variant='transparent'>
            <KronixLogo />
          </ActionIcon>
        </NavLink>
      </div>
    );
  }
);

export const KronixLogo = () => {
  return <img src={KronixIcon} alt={t`Kronix Logo`} height={28} />;
};
