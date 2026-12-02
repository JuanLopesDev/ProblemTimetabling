"""Audita o resultado sem usar o avaliador como única prova de correção.

Execute da raiz: python -m scripts.verificar_motor
"""
import json
from collections import Counter
from dataclasses import asdict
from pathlib import Path

from timetabling_api.benchmarks.dados_teste import gerar_instancia_referencia
from timetabling_api.core import (
    Alocacao, ConfiguracaoMotor, DiaSemana, Disciplina, InstanciaTimetabling,
    Professor, Slot, Turma, Turno, gerar_horario,
)


def auditar(instancia, resultado):
    assert resultado.metricas.valida, asdict(resultado.metricas)
    assert Counter(i.alocacao_id for i in resultado.grade) == Counter({a.id: a.carga_horaria for a in instancia.alocacoes})
    professores = {p.id: p for p in instancia.professores}
    turmas = {t.id: t for t in instancia.turmas}
    alocacoes = {a.id: a for a in instancia.alocacoes}
    prof_slots, turma_slots = set(), set()
    for aula in resultado.grade:
        a = alocacoes[aula.alocacao_id]
        assert (a.professor_id, a.turma_id, a.disciplina_id) == (aula.professor_id, aula.turma_id, aula.disciplina_id)
        assert aula.slot.id in professores[aula.professor_id].disponibilidade
        assert aula.slot.turno == turmas[aula.turma_id].turno
        assert (aula.professor_id, aula.slot.id) not in prof_slots
        assert (aula.turma_id, aula.slot.id) not in turma_slots
        prof_slots.add((aula.professor_id, aula.slot.id))
        turma_slots.add((aula.turma_id, aula.slot.id))


def exemplo():
    slots = tuple(Slot(f'S{i+1}', DiaSemana.SEGUNDA, Turno.MANHA, 480+i*50, 50) for i in range(3))
    return InstanciaTimetabling(
        slots=slots,
        professores=(Professor('P1', 'Ana', frozenset({'S1','S2','S3'})), Professor('P2', 'Bruno', frozenset({'S1','S2','S3'}))),
        disciplinas=(Disciplina('D1', 'Matemática'), Disciplina('D2', 'História')),
        turmas=(Turma('T1', '1º Ano A', 'Ensino Médio', Turno.MANHA),),
        alocacoes=(Alocacao('A1','P1','D1','T1',2), Alocacao('A2','P2','D2','T1',1)),
    )


def main():
    report = []
    for nome, instancia, seed in [('exemplo', exemplo(), 42)] + [
        (f'referencia-{seed}', gerar_instancia_referencia(42), seed) for seed in [42, 123, 2026]
    ]:
        result = gerar_horario(instancia, ConfiguracaoMotor(semente=seed))
        # A falha heurística é registrada, nunca contada como grade válida.
        if result.metricas.valida:
            auditar(instancia, result)
        record = {'cenario': nome, 'semente': seed, 'aulas': len(result.grade), 'metricas': asdict(result.metricas),
                  'valida': result.metricas.valida, 'segundos': round(result.tempo_execucao_segundos, 4),
                  'custo_inicial_ag': result.historico_custo_ga[0], 'custo_final_ag': result.historico_custo_ga[-1],
                  'custo_final_sa': result.historico_custo_sa[-1]}
        if nome == 'exemplo':
            record['grade'] = [asdict(item) for item in result.grade]
            assert result.grade == gerar_horario(instancia, ConfiguracaoMotor(semente=seed)).grade
        report.append(record)
        print(json.dumps(record, ensure_ascii=False), flush=True)
    Path('artifacts').mkdir(exist_ok=True)
    Path('artifacts/motor-results.json').write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding='utf-8')


if __name__ == '__main__':
    main()
