#!/bin/bash
spamassassin_rsconf_component() {
rsconf_yum_install spamassassin
rsconf_service_prepare 'spamassassin' '/etc/systemd/system/spamassassin.service' '/etc/systemd/system/spamassassin.service.d' '/etc/mail/spamassassin' '/etc/sysconfig/spamassassin'
rsconf_install_access '700' 'root' 'root'
rsconf_install_directory '/srv/spamassassin'
rsconf_install_access '444' 'root' 'root'
rsconf_install_file '/etc/sysconfig/spamassassin' '1a1d75532c3732f270e04b9a6d2c076e'
rsconf_install_file '/etc/mail/spamassassin/spamc.conf' 'e8ebe857cf81d6cf9c39e070099bf0ec'
rsconf_install_file '/etc/mail/spamassassin/99-rsconf.cf' '3daabb145f393f346fe52f60c2ec116d'
spamassassin_main
rsconf_install_access '755' 'root' 'root'
rsconf_install_directory '/etc/systemd/system/spamassassin.service.d'
rsconf_install_access '444' 'root' 'root'
rsconf_install_file '/etc/systemd/system/spamassassin.service.d/99-rsconf.conf' '2c2e255f803b35ea7fe439e5ae845243'
}
#!/bin/bash

spamassassin_main() {
    # sa-update only updates when a spamd process is running, and condrestarts
    # spamassassin.service when the rules change
    systemctl enable --now sa-update.timer
}

