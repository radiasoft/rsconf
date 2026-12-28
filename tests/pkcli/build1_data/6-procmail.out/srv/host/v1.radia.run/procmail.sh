#!/bin/bash
procmail_rsconf_component() {
rsconf_install_access '700' '2002' '2002'
rsconf_install_directory '/home/joeblow/procmail'
rsconf_install_access '400' '2002' '2002'
rsconf_install_file '/home/joeblow/.procmailrc' '9574aae8a7d30585ac94a0a8ee5e4aad'
rsconf_install_access '600' '2002' '2002'
rsconf_install_ensure_file_exists '/home/joeblow/procmail/log'
rsconf_install_ensure_file_exists '/home/joeblow/.bivio_procmailrc'
rsconf_install_access '700' '2003' '2003'
rsconf_install_directory '/home/marysmith/procmail'
rsconf_install_access '400' '2003' '2003'
rsconf_install_file '/home/marysmith/.procmailrc' '132869d542d539592ccb4fedb6b301d2'
rsconf_install_access '600' '2003' '2003'
rsconf_install_ensure_file_exists '/home/marysmith/procmail/log'
rsconf_install_ensure_file_exists '/home/marysmith/.bivio_procmailrc'
}
