"""spamassassin from the distribution package

:copyright: Copyright (c) 2026 RadiaSoft LLC.  All Rights Reserved.
:license: http://www.apache.org/licenses/LICENSE-2.0.html
"""

from pykern import pkio
from rsconf import component
from rsconf import systemd

#: POSIT: same socket as the spamd component so spamc.conf is unchanged
_RUN_D = pkio.py_path("/run/spamd")
_CONF_D = pkio.py_path("/etc/mail/spamassassin")
_SYSCONFIG_F = pkio.py_path("/etc/sysconfig/spamassassin")


class T(component.T):
    def internal_build_compile(self):
        self.buildt.require_component("base_all")
        jc, z = self.j2_ctx_init()
        z._socket_f = _RUN_D.join("spamd.sock")
        z._run_d = systemd.unit_run_d(jc, self.name)
        z._runtime_d = _RUN_D
        z._trusted_networks = " ".join(
            self.buildt.get_component("network").trusted_nets()
        )

    def internal_build_write(self):
        jc = self.j2_ctx
        z = jc[self.name]
        self.append_root_bash("rsconf_yum_install spamassassin")
        systemd.unit_prepare(self, jc, watch_files=(_CONF_D, _SYSCONFIG_F))
        # Pyzor, etc. need a $HOME so --helper-home-dir
        self.install_access(mode="700", owner=jc.rsconf_db.root_u)
        self.install_directory(z._run_d)
        self.install_access(mode="444")
        self.install_resource(
            "spamassassin/sysconfig",
            jc,
            _SYSCONFIG_F,
        )
        self.install_resource(
            "spamassassin/spamc.conf",
            jc,
            _CONF_D.join("spamc.conf"),
        )
        self.install_resource(
            "spamassassin/rsconf.cf",
            jc,
            _CONF_D.join("99-rsconf.cf"),
        )
        self.append_root_bash_with_main(jc)
        systemd.install_unit_override(self, jc)
        systemd.unit_enable(self, jc)
