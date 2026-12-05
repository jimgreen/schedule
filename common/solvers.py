from __future__ import annotations

import importlib.util
import shutil
import threading
import time
from dataclasses import dataclass
from typing import Any

from .schemas import SolveReport, SolverSettings


class SolverUnavailable(RuntimeError):
    """所选严格 MILP 求解器未安装或不可用时抛出，绝不静默降级为 LP。"""


@dataclass(frozen=True)
class SolverInfo:
    name: str
    available: bool
    require_milp: bool = True
    executable: str | None = None
    message: str = ""


class SolverFactory:
    _names = ("highs", "cplex", "cbc")
    _catalog_lock = threading.RLock()
    _catalog_cache: dict[str, SolverInfo] | None = None

    @classmethod
    def catalog(cls, *, refresh: bool = False) -> dict[str, SolverInfo]:
        """探测可用严格 MILP 求解器并缓存结果，避免每次状态查询反复扫描磁盘 PATH。"""
        if not refresh and cls._catalog_cache is not None:
            return dict(cls._catalog_cache)
        with cls._catalog_lock:
            if not refresh and cls._catalog_cache is not None:
                return dict(cls._catalog_cache)
            result: dict[str, SolverInfo] = {}
            for name in cls._names:
                available, executable, message = cls._probe(name)
                result[name] = SolverInfo(name=name, available=available, executable=executable, message=message)
            cls._catalog_cache = result
            return dict(result)

    @classmethod
    def default_available(cls) -> str:
        """返回首个可用的 MILP 求解器名称，若均不可用则返回 highs。"""
        cat = cls.catalog()
        for name in cls._names:
            if cat[name].available:
                return name
        return "highs"

    @classmethod
    def _probe(cls, name: str) -> tuple[bool, str | None, str]:
        """采用模块与 PATH 快速探测，避免在缺失 CPLEX 时调用子进程阻塞。"""
        if name == "cplex":
            if importlib.util.find_spec("cplex") is not None:
                return True, "python:cplex", "CPLEX Python API 可用"
            executable = shutil.which("cplex")
            return bool(executable), executable, "CPLEX 可执行文件可用" if executable else "未安装 CPLEX"
        if name == "highs":
            if importlib.util.find_spec("highspy") is not None:
                return True, "python:highspy", "HiGHS Python API 可用"
            executable = shutil.which("highs")
            return bool(executable), executable, "HiGHS 可执行文件可用" if executable else "未安装 HiGHS"
        executable = shutil.which("cbc")
        return bool(executable), executable, "CBC 可执行文件可用" if executable else "未安装 CBC"

    @classmethod
    def create(cls, name: str, settings: SolverSettings | None = None) -> Any:
        settings = settings or SolverSettings(name=name)
        normalized = name.lower().strip()
        if normalized not in cls._names:
            raise SolverUnavailable(f"未知求解器 '{name}'。必须使用严格 MILP 求解器（highs/cplex/cbc），不降级为 LP。")
        available, _executable, _message = cls._probe(normalized)
        if not available:
            raise SolverUnavailable(f"MILP 求解器 '{normalized}' 未安装或不可执行。")
        solver_name = normalized
        if normalized == "cplex" and importlib.util.find_spec("cplex") is not None:
            solver_name = "cplex_direct"
        try:
            from pyomo.environ import SolverFactory as PyomoSolverFactory

            solver = PyomoSolverFactory(solver_name)
        except Exception as exc:
            raise SolverUnavailable(f"无法加载 MILP 求解器 '{normalized}': {exc}") from exc

        if normalized == "cplex":
            solver.options["timelimit"] = settings.time_limit_seconds
            solver.options["mipgap"] = settings.mip_gap
        elif normalized == "highs":
            solver.options["time_limit"] = settings.time_limit_seconds
            solver.options["mip_rel_gap"] = settings.mip_gap
            solver.options["presolve"] = "on"
            solver.options["mip_heuristic_effort"] = 0.2
        elif normalized == "cbc":
            solver.options["seconds"] = settings.time_limit_seconds
            solver.options["ratio"] = settings.mip_gap
        return solver

    @classmethod
    def solve(cls, model: Any, settings: SolverSettings) -> SolveReport:
        solver = cls.create(settings.name, settings)
        started = time.perf_counter()
        result = solver.solve(model, tee=False, load_solutions=False)
        elapsed = time.perf_counter() - started
        status = str(result.solver.status)
        termination = str(result.solver.termination_condition)

        # 仅在存在可行解或最优解时回填变量，防止不可行时抛异常
        feasible_terms = {"optimal", "feasible", "locallyoptimal", "maxtimelimit", "maxiterations"}
        if termination.lower() in feasible_terms and len(result.solution) > 0:
            model.solutions.load_from(result)
        elif termination.lower() in feasible_terms:
            # appsi/highs 等直连接口可能已直接写入变量值
            try:
                model.solutions.load_from(result)
            except Exception:
                pass

        objective = None
        try:
            from pyomo.environ import value

            objective = float(value(model.objective))
        except Exception:
            objective = None

        gap = None
        for attr in ("mip_gap", "gap"):
            raw = getattr(result.solver, attr, None)
            if raw is not None:
                try:
                    gap = float(raw)
                except (TypeError, ValueError):
                    pass
                break

        msg = f"{settings.name} 求解结束：{termination}"
        if termination.lower() in {"infeasible", "infeasibleorunbounded"}:
            msg = f"{settings.name} 判定模型不可行（{termination}），请检查负荷边界、储能/储氢约束或设备容量配置。"

        return SolveReport(
            solver=settings.name,
            status=status,
            termination=termination,
            objective=round(objective, 4) if objective is not None else None,
            mip_gap=round(gap, 6) if gap is not None else None,
            elapsed_seconds=round(elapsed, 4),
            message=msg,
        )
