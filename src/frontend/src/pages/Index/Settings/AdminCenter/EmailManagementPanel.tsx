import { t } from '@lingui/core/macro';
import { Accordion } from '@mantine/core';

import { StylishText } from '../../../../components/items/StylishText';
import { ConfigValueList } from '../../../../components/settings/ConfigValueList';
import { EmailTable } from '../../../../tables/settings/EmailTable';

export default function UserManagementPanel() {
  return (
    <Accordion multiple defaultValue={['emails']}>
      <Accordion.Item value='emails' key='emails'>
        <Accordion.Control>
          <StylishText size='lg'>{t`Email Messages`}</StylishText>
        </Accordion.Control>
        <Accordion.Panel>
          <EmailTable />
        </Accordion.Panel>
      </Accordion.Item>
      <Accordion.Item value='settings' key='settings'>
        <Accordion.Control>
          <StylishText size='lg'>{t`Settings`}</StylishText>
        </Accordion.Control>
        <Accordion.Panel>
          <ConfigValueList
            key='email_settings'
            keys={[
              'KRONIX_EMAIL_BACKEND',
              'KRONIX_EMAIL_HOST',
              'KRONIX_EMAIL_PORT',
              'KRONIX_EMAIL_USERNAME',
              'KRONIX_EMAIL_PASSWORD',
              'KRONIX_EMAIL_PREFIX',
              'KRONIX_EMAIL_TLS',
              'KRONIX_EMAIL_SSL',
              'KRONIX_EMAIL_SENDER'
            ]}
          />
        </Accordion.Panel>
      </Accordion.Item>
    </Accordion>
  );
}
