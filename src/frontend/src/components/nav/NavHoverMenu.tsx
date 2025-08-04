import { UnstyledButton } from '@mantine/core';

import { KronixLogo } from '../items/KronixLogo';

export function NavHoverMenu({
  openDrawer
}: Readonly<{
  openDrawer: () => void;
}>) {
  return (
    <UnstyledButton onClick={() => openDrawer()} aria-label='navigation-menu'>
      <KronixLogo />
    </UnstyledButton>
  );
}
