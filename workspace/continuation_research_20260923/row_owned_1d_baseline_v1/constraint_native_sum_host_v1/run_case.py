"""Execute the authenticated parent runner with only its SUM provider changed."""
import prepare
exec(compile(prepare.runner_source(),'constraint_native_sum_runner.py','exec'),globals())
