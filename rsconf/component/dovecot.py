"""create dovecot configuration

:copyright: Copyright (c) 2018 Bivio Software, Inc.  All Rights Reserved.
:license: http://www.apache.org/licenses/LICENSE-2.0.html
"""

from pykern import pkcollections
from pykern import pkcompat
from pykern import pkio
from pykern import pkjson
from pykern.pkdebug import pkdp
from rsconf import component
from rsconf import db
from rsconf import systemd
import hashlib
import secrets


CONF_ROOT_D = pkio.py_path("/etc/dovecot")
CONF_D = CONF_ROOT_D.join("conf.d")
_PKI_D = pkio.py_path("/etc/pki/dovecot")
_PASSWORD_SECRET_JSON_F = "dovecot_password.json"
_PASSWORD_SECRET_F = "dovecot_password"
_PASSWORD_VISIBILITY = "host"


class T(component.T):
    def internal_build_compile(self):
        self.buildt.require_component("postfix", "base_users")
        jc = self.j2_ctx = self.hdb.j2_ctx_copy()
        z = jc.dovecot
        z.base_users = self.buildt.get_component("base_users")
        z.base_users.add_mailboxes(z.alias_users + list(z.pop_users.keys()))
        z.network = self.buildt.get_component("network")
        nc = z.network.add_public_tcp_ports(["pop3s"])

    def internal_build_write(self):
        from rsconf import systemd
        from rsconf.component import db_bkp

        jc = self.j2_ctx

        z = jc.dovecot
        # dependency not strictly necessary but logical
        self.append_root_bash("rsconf_yum_install dovecot")
        z.passdb_scheme = "SHA512-CRYPT"
        z.user_mail_d = "Maildir"
        # Needs to happen first to get read for install
        self.service_prepare(
            [CONF_ROOT_D] if jc.rsconf_db.is_centos7 else [CONF_ROOT_D, _PKI_D],
        )
        z.pop_users_flattened = self._pop_users_flattened()
        self._alias_users()
        self.install_access(mode="400", owner=jc.rsconf_db.root_u)
        self._install_tls(jc, z)
        z.users_f = CONF_ROOT_D.join("users")
        z.run_u = "dovecot"
        # general config needs public access
        self.install_access(mode="444")
        self.install_resource(
            "dovecot/rsconf.conf",
            jc,
            CONF_D.join("99-rsconf.conf"),
        )
        # password file needs to be readable by dovecot user
        self.install_access(
            mode="440",
            owner=jc.rsconf_db.root_u,
            group=z.run_u,
        )
        self.install_resource(
            "dovecot/users",
            jc,
            z.users_f,
        )
        self.install_access(mode="700", owner=jc.rsconf_db.root_u)
        db_bkp_root_d = systemd.unit_run_d(jc, self.name)
        self.install_directory(db_bkp_root_d)
        db_bkp.install_script_and_subdir(
            self,
            jc,
            run_d=db_bkp_root_d,
            run_u=jc.rsconf_db.root_u,
        )

    def _install_tls(self, jc, z):
        if jc.rsconf_db.is_centos7:
            kc = self.install_tls_key_and_crt(jc.rsconf_db.host, CONF_ROOT_D)
            z.tls_crt = kc.crt
            z.tls_key = kc.key
            return
        # 10-ssl.conf reads these paths while it is parsed, before
        # 99-rsconf.conf can override them, and dovecot 2.3 on Alma 9 no longer
        # creates a self-signed cert on install.
        kc = component.tls_key_and_crt(self.hdb, jc.rsconf_db.host)
        z.tls_crt = self.install_abspath(
            kc.crt,
            _PKI_D.join("certs", "dovecot.pem"),
            ignore_exists=True,
        )
        z.tls_key = self.install_abspath(
            kc.key,
            _PKI_D.join("private", "dovecot.pem"),
            ignore_exists=True,
        )

    def _setup_procmail(self, i, is_alias=False):
        jc = self.j2_ctx
        z = jc.dovecot
        z.procmail_d = i.home_d.join("procmail")
        z.procmail_log_f = z.procmail_d.join("log")
        z.procmail_deliver = (
            "! " + i.email if is_alias else "| /usr/libexec/dovecot/deliver"
        )
        z.procmail_spam_level = i.setdefault("spam_level", 3)
        z.procmail_want_include = i.get("procmail_want_include", False)
        self.install_access(mode="700", owner=i.uid, group=i.gid)
        self.install_directory(z.procmail_d)
        self.install_access(mode="400")
        self.install_resource(
            "dovecot/procmailrc",
            jc,
            i.home_d.join(".procmailrc"),
        )
        self.install_access(mode="600")
        self.install_ensure_file_exists(z.procmail_log_f)

    def _pop_users_flattened(self):
        jc = self.j2_ctx
        z = jc.dovecot
        pw_f = db.secret_path(
            jc,
            _PASSWORD_SECRET_JSON_F,
            visibility=_PASSWORD_VISIBILITY,
        )
        pw_modified = False
        if pw_f.check():
            with pw_f.open() as f:
                pw_db = pkjson.load_any(f)
        else:
            pw_db = pkcollections.Dict()
        res = []
        for u, v in z.pop_users.items():
            if not isinstance(v, dict):
                v = pkcollections.Dict(password=v, username=u)
            if not v.username in pw_db:
                pw_modified = True
                pw_db[v.username] = (
                    "{" + z.passdb_scheme + "}" + _sha512_crypt(v.password)
                )
            i = z.base_users.user_spec(u)
            i.pw_hash = pw_db[v.username]
            i.username = v.username
            i.home_d = db.user_home_path(u)
            res.append(i)
            self._setup_procmail(i)
            self.install_access(mode="700", owner=i.uid, group=i.gid)
            self.install_directory(i.home_d.join(z.user_mail_d))
        if pw_modified:
            pkjson.dump_pretty(pw_db, filename=pw_f)
        return sorted(res, key=lambda x: x.username)

    def _alias_users(self):
        jc = self.j2_ctx
        z = jc.dovecot
        for u in z.alias_users:
            i = z.base_users.user_spec(u)
            i.home_d = db.user_home_path(u)
            self._setup_procmail(i, is_alias=True)


def _sha512_crypt(password):
    from rsconf import db, shacrypt512

    return shacrypt512.shacrypt(
        pkcompat.to_bytes(password),
        pkcompat.to_bytes("$6$" + db.random_string(length=16)),
    )
