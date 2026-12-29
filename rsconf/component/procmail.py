"""procmail local delivery with spam filtering

:copyright: Copyright (c) 2026 RadiaSoft LLC.  All Rights Reserved.
:license: http://www.apache.org/licenses/LICENSE-2.0.html
"""

from rsconf import component
from rsconf import db

#: caught-spam3 and caught-spam4 are only written at or below this level
_DEFAULT_SPAM_LEVEL = 3


class T(component.T):
    def internal_build_compile(self):
        self.buildt.require_component("base_users", "postfix")
        jc, z = self.j2_ctx_init()
        z._base_users = self.buildt.get_component("base_users")
        z._base_users.add_mailboxes(z.users)

    def internal_build_write(self):
        for u in sorted(self.j2_ctx[self.name].users):
            self._install_user(u)

    def _install_user(self, user):
        jc = self.j2_ctx
        z = jc[self.name]
        i = z._base_users.user_spec(user)
        h = db.user_home_path(user)
        z._include_f = h.join(".bivio_procmailrc")
        z._procmail_d = h.join("procmail")
        z._log_f = z._procmail_d.join("log")
        z._spam_level = i.pksetdefault(spam_level=_DEFAULT_SPAM_LEVEL).spam_level
        self.install_access(mode="700", owner=i.uid, group=i.gid)
        self.install_directory(z._procmail_d)
        self.install_access(mode="400")
        self.install_resource("procmail/procmailrc", jc, h.join(".procmailrc"))
        self.install_access(mode="600")
        self.install_ensure_file_exists(z._log_f)
        self.install_ensure_file_exists(z._include_f)
