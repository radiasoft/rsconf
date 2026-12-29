"""create base os configuration

:copyright: Copyright (c) 2017 RadiaSoft LLC.  All Rights Reserved.
:license: http://www.apache.org/licenses/LICENSE-2.0.html
"""

from pykern.pkcollections import PKDict
from pykern.pkdebug import pkdp
from rsconf import component
import copy


class T(component.T):
    def add_mailboxes(self, users):
        """Deliver mail for `users` locally instead of forwarding to their email

        Must be called before `internal_build_write`, that is, from the
        `internal_build_compile` of a component that requires this one.

        Args:
            users (iterable): user names
        """
        self._mailboxes.update(users)

    def internal_build_compile(self):
        self.buildt.require_component("base_os", "network")
        jc, z = self.j2_ctx_init()
        z.email_aliases = PKDict()
        z.added = PKDict()
        z.setdefault("root_bashrc_aux", "")
        z.setdefault("radia_run_branch_home_env", "")
        self._mailboxes = set()
        z.add_cmds = ""
        p = self.buildt.get_component("network").has_public_ssh()
        for u in z.add:
            assert not u in z.added, "{}: duplicate user".format(u)
            i = copy.deepcopy(z.spec[u])
            i.name = u
            i.setdefault("gid", i.uid)
            s = 1 if i.setdefault("want_shell", False) else ""
            z.add_cmds += "base_users_add '{name}' '{uid}' '{gid}' '{s}'\n".format(
                s=s, **i
            )
            i._ssh_key = p and i.get("public_ssh_key")
            z.added[u] = i

    def internal_build_write(self):
        from rsconf.component import bkp

        def _email_aliases():
            for u, i in z.added.items():
                z.email_aliases[u] = (
                    None
                    if i.setdefault("want_mailbox", u in self._mailboxes)
                    else i.email
                )

        def _user_keys():
            for u in z.add:
                if k := z.added[u]._ssh_key:
                    self.append_root_bash(f"rsconf_append_authorized_key '{u}' '{k}'")

        jc = self.j2_ctx
        z = jc.base_users
        _email_aliases()
        self.install_access(mode="400", owner=jc.rsconf_db.root_u)
        self.install_resource(
            "base_users/root_post_bivio_bashrc",
            jc,
            "/root/.post_bivio_bashrc",
        )
        bkp.append_authorized_key(self, jc)
        self.append_root_bash_with_main(jc)
        _user_keys()
        # latest bash environment used by other scripts
        self.append_root_bash("install_source_bashrc")

    def user_spec(self, name):
        return copy.deepcopy(self.j2_ctx.base_users.added[name])
