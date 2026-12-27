"""One entry point for production frames and measured repetitions."""

from pyiv.command import CLICommand

from waxworks.actions import OperatorActions


class RenderCommand(CLICommand):
    """Run the production worker once or repeat its work for a benchmark."""

    @classmethod
    def get_name(cls):
        return "render"

    @classmethod
    def get_description(cls):
        return "Render selected production frames, optionally measuring repetitions"

    @classmethod
    def add_args(cls, parser):
        parser.add_argument("project", help="Stable production ID")
        parser.add_argument(
            "--frames",
            required=True,
            nargs="+",
            help="Absolute frames, separated by spaces or commas",
        )
        parser.add_argument(
            "--benchmark",
            action="store_true",
            help="Warm up and measure repeated renders",
        )
        parser.add_argument(
            "--watcher",
            action="store_true",
            help="Submit to the running local Metal watcher",
        )

    def run(self):
        args = ["--project", self.args.project, "--frames", ",".join(self.args.frames)]
        if self.args.benchmark:
            args.append("--benchmark")
        command = ["timeline-render", *args]
        if self.args.watcher:
            command = ["watch", "--", "--submit", "timeline-render", "--", *args]
        else:
            from uuid import uuid4

            command.extend(["--job-id", uuid4().hex])
        self._exit_code = self.injector.inject(OperatorActions).production(command)
