import { t } from '@lingui/core/macro';

import { ActionButton } from '@lib/components/ActionButton';
import { KronixIcon } from '../../functions/icons';

export default function RemoveRowButton({
  onClick,
  tooltip = t`Remove this row`
}: Readonly<{
  onClick: () => void;
  tooltip?: string;
}>) {
  return (
    <ActionButton
      onClick={onClick}
      icon={<KronixIcon icon='square_x' />}
      tooltip={tooltip}
      tooltipAlignment='top-end'
      color='red'
    />
  );
}
