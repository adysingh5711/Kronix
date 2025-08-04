import { t } from '@lingui/core/macro';
import {
  ActionIcon,
  Button,
  CopyButton as MantineCopyButton,
  type MantineSize,
  Text,
  Tooltip
} from '@mantine/core';

import { KronixIcon } from '../../functions/icons';

import type { JSX } from 'react';

export function CopyButton({
  value,
  label,
  content,
  size
}: Readonly<{
  value: any;
  label?: string;
  content?: JSX.Element;
  size?: MantineSize;
}>) {
  const ButtonComponent = label ? Button : ActionIcon;

  return (
    <MantineCopyButton value={value}>
      {({ copied, copy }) => (
        <Tooltip label={copied ? t`Copied` : t`Copy`} withArrow>
          <ButtonComponent
            color={copied ? 'teal' : 'gray'}
            onClick={copy}
            variant='transparent'
            size={size ?? 'sm'}
          >
            {copied ? (
              <KronixIcon icon='check' />
            ) : (
              <KronixIcon icon='copy' />
            )}
            {content}
            {label && (
              <Text p={size ?? 'sm'} size={size ?? 'sm'}>
                {label}
              </Text>
            )}
          </ButtonComponent>
        </Tooltip>
      )}
    </MantineCopyButton>
  );
}
