"""CRUD de todos os recursos editáveis do roteador REST."""
from django.test import TestCase
from rest_framework.test import APIClient
from timetabling_api.models import Usuario


class TestRecursosRest(TestCase):
    def test_crud_dos_treze_recursos(self):
        admin = Usuario.objects.create(email='admin@rest.test', papel='ADMIN', senha_hash='!')
        client = APIClient()
        client.force_authenticate(admin)
        created = []

        def crud(resource, data, changes):
            root = f'/api/{resource}/'
            response = client.post(root, data, format='json')
            self.assertEqual(response.status_code, 201, (resource, response.data))
            pk = response.data['id']
            url = f'{root}{pk}/'
            self.assertEqual(client.get(root).status_code, 200)
            self.assertEqual(client.get(url).status_code, 200)
            updated = client.patch(url, changes, format='json')
            self.assertEqual(updated.status_code, 200, (resource, updated.data))
            for key, value in changes.items():
                if key != 'senha':
                    self.assertEqual(updated.data[key], value)
            created.append(url)
            return pk

        user = crud('usuarios', {'nome': 'Ana', 'email': 'ana@rest.test', 'papel': 'PROFESSOR', 'senha': 'Teste123!'}, {'nome': 'Ana Silva'})
        prof = crud('professores', {'usuario': user, 'matricula': 'P1'}, {'matricula': 'P2'})
        disc = crud('disciplinas', {'nome': 'Matemática'}, {'nome': 'Matemática I'})
        period = crud('periodos-letivos', {'rotulo': '2026.2', 'data_inicio': '2026-08-01', 'data_fim': '2026-12-20'}, {'rotulo': '2026 segundo semestre'})
        course = crud('cursos', {'nome': 'Médio', 'nivel_ensino': 'MEDIO'}, {'nome': 'Ensino Médio'})
        turma = crud('turmas', {'curso': course, 'periodo_letivo': period, 'serie': '1', 'identificador': 'A', 'turno': 'MANHA', 'qtd_alunos': 20}, {'qtd_alunos': 25})
        pa = crud('periodos-aula', {'turno': 'MANHA', 'ordem': 1, 'hora_inicio': '08:00', 'duracao_min': 50}, {'duracao_min': 45})
        slot = crud('slots', {'periodo_aula': pa, 'dia_semana': 'SEG'}, {'dia_semana': 'SAB'})
        crud('professores-disciplinas', {'professor': prof, 'disciplina': disc}, {'disciplina': disc})
        crud('cursos-disciplinas', {'curso': course, 'disciplina': disc, 'serie': '1', 'aulas_semana': 2}, {'aulas_semana': 3})
        crud('disponibilidades', {'professor': prof, 'slot': slot, 'periodo_letivo': period}, {'slot': slot})
        crud('alocacoes', {'professor': prof, 'disciplina': disc, 'turma': turma, 'aulas_semana': 1}, {'aulas_semana': 2})
        crud('preferencias-disciplinas', {'professor': prof, 'disciplina': disc, 'ordem': 1}, {'ordem': 2})
        for resource in ['execucoes', 'aulas-agendadas', 'diagnosticos']:
            self.assertEqual(client.get(f'/api/{resource}/').status_code, 200)
            self.assertEqual(client.post(f'/api/{resource}/', {}, format='json').status_code, 405)
        for url in reversed(created):
            response = client.delete(url)
            self.assertEqual(response.status_code, 204, (url, response.data))
            self.assertEqual(client.get(url).status_code, 404)
