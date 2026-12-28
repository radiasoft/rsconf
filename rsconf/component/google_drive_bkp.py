"""backup Google Drive shared drives with rclone

:copyright: Copyright (c) 2026 RadiaSoft LLC.  All Rights Reserved.
:license: http://www.apache.org/licenses/LICENSE-2.0.html
"""

from pykern.pkcollections import PKDict
from rsconf import component
from rsconf import db
from rsconf import systemd

_DB_SUBDIR = "db"
_GOOGLE_JSON_F = "google_drive_bkp_google.json"
#: implicit directory name used by rclone relative to $XDG_CONFIG_HOME
_RCLONE_SUBDIR = "rclone"
_RCLONE_CONF_F = "google_drive_bkp_rclone.conf"
_XDG_CONFIG_SUBDIR = "rclone-config"


class T(component.T):
    def internal_build(self):
        self.buildt.require_component("docker")
        jc, z = self.j2_ctx_init()
        self.j2_ctx_pksetdefault(
            PKDict(
                google_drive_bkp=PKDict(
                    checkers=6,
                    docker_image="docker.io/radiasoft/util",
                    # POSIT: same as remote name inside _RCLONE_CONF_F
                    rclone_remote=self.name,
                    tpslimit=3.3,
                    tpslimit_burst=10,
                ),
            ),
        )
        z._run_u = jc.rsconf_db.run_u
        run_d = systemd.unit_run_d(jc, self.name)
        z._db_d = run_d.join(_DB_SUBDIR)
        z._run_f = run_d.join("run")
        z._xdg_config_home = run_d.join(_XDG_CONFIG_SUBDIR)
        z._rclone_d = z._xdg_config_home.join(_RCLONE_SUBDIR)
        systemd.timer_prepare(
            self,
            jc,
            docker_exec=z._run_f,
            on_calendar=z.on_calendar,
        )
        systemd.docker_unit_enable(
            self,
            jc,
            image=z.docker_image,
            run_u=z._run_u,
        )
        self.install_access(mode="500", owner=z._run_u)
        self.install_resource("google_drive_bkp/run.sh", jc, z._run_f)
        self.install_access(mode="700")
        self.install_directory(z._db_d)
        self.install_directory(z._xdg_config_home)
        self.install_directory(z._rclone_d)
        self.install_access(mode="400")
        self.install_abspath(
            db.secret_path(jc, _RCLONE_CONF_F),
            z._rclone_d.join("rclone.conf"),
        )
        self.install_abspath(
            db.secret_path(jc, _GOOGLE_JSON_F),
            # POSIT: same name inside _RCLONE_CONF_F
            z._rclone_d.join(_GOOGLE_JSON_F),
        )
