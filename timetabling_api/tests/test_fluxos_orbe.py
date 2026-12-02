"""Regressões por fluxos HTTP reais, sessões, permissões e persistência."""

from django.contrib.auth.hashers import check_password
from django.test import TestCase
from rest_framework.test import APIClient

from timetabling_api.models import (
    Alocacao, AulaAgendada, Curso, Disciplina, Disponibilidade, PeriodoAula,
    Professor, Slot, Turma, Usuario,
)


class TestFluxosOrbe(TestCase):
    def setUp(self):
        self.client = APIClient(enforce_csrf_checks=True)
        self.client.get('/api/ui/estado/')
        self.csrf(self.client)
        response = self.client.post('/api/ui/contas/', {
            'name': 'Administrador Orbe', 'email': 'admin@orbe.test',
            'password': 'teste123', 'role': 'ADMIN',
        }, format='json')
        self.assertEqual(response.status_code, 200, response.data)
        self.admin = Usuario.objects.get(email='admin@orbe.test')

    def csrf(self, client):
        client.credentials(HTTP_X_CSRFTOKEN=client.cookies['csrftoken'].value)

    def account(self, email, role, name='Nome preservado'):
        response = self.client.post('/api/ui/contas/', {
            'name': name, 'email': email, 'password': 'teste123', 'role': role,
        }, format='json')
        self.assertEqual(response.status_code, 200, response.data)
        return Usuario.objects.get(email=email)

    def login(self, email, role, password='teste123'):
        client = APIClient(enforce_csrf_checks=True)
        client.get('/api/ui/estado/')
        self.csrf(client)
        response = client.post('/api/ui/login/', {
            'email': email, 'password': password, 'role': role,
        }, format='json')
        self.assertEqual(response.status_code, 200, response.data)
        return client

    def save(self, client, section, data, rid=None):
        url = f'/api/ui/registros/{section}/' + (f'{rid}/' if rid else '')
        response = (client.put if rid else client.post)(url, data, format='json')
        self.assertEqual(response.status_code, 200, response.data)
        return response.data

    def test_fluxo_cadastro_disponibilidade_geracao_historico(self):
        coord = self.account('coord@orbe.test', 'COORDENADOR')
        prof = self.account('ana@orbe.test', 'PROFESSOR', 'Ana da Silva')
        self.account('outro@orbe.test', 'PROFESSOR')
        coord_client = self.login(coord.email, coord.papel)
        prof_client = self.login(prof.email, prof.papel)
        self.save(coord_client, 'academic', {'tipo': 'Curso', 'nome': 'Ensino Médio', 'detalhes': 'Ensino Médio'})
        state = self.save(coord_client, 'academic', {'tipo': 'Disciplina', 'nome': 'Matemática'})
        disc = next(r for r in state['academic'] if r['tipo'] == 'Disciplina')
        state = self.save(coord_client, 'academic', {
            'tipo': 'Turma', 'nome': '1º Ano A', 'curso': 'Ensino Médio', 'turno': 'Manhã', 'qtd_alunos': '27',
        })
        turma = next(r for r in state['academic'] if r['tipo'] == 'Turma')
        self.assertEqual(turma['qtd_alunos'], '27')
        for day in ['Segunda-feira', 'Sábado']:
            state = self.save(coord_client, 'slots', {'dia': day, 'inicio': '07:00', 'duracao': '50', 'turno': 'Manhã'})
        slots = [r['id'] for r in state['slots']]
        response = prof_client.put('/api/ui/disponibilidade/', {'email': prof.email, 'slotIds': slots}, format='json')
        self.assertEqual(response.status_code, 200, response.data)
        self.assertEqual(Disponibilidade.objects.count(), 2)
        self.assertEqual([a['email'] for a in response.data['accounts']], [prof.email])
        state = self.save(coord_client, 'allocations', {
            'professor': prof.email, 'materia': disc['id'], 'turma': turma['id'], 'aulas': '2',
        })
        payload = {'periodo_letivo_id': state['periodo_letivo']['id'], 'solicitado_por_id': self.admin.pk, 'semente': 42}
        result = coord_client.post('/api/execucoes/gerar/', payload, format='json')
        self.assertEqual(result.status_code, 201, result.data)
        self.assertEqual(result.data['solicitado_por'], coord.pk)
        self.assertEqual(result.data['metricas']['violacoes_fortes'], 0)
        self.assertEqual(len(result.data['grade']), 2)
        self.assertEqual(AulaAgendada.objects.count(), 2)
        self.assertIn('Sábado', [a['dia'] for a in result.data['grade']])
        self.assertEqual(result.data['grade'][0]['professor'], 'Ana da Silva')
        grade = prof_client.get('/api/ui/estado/').data['ultima_execucao']
        self.assertEqual(len(grade['grade']), 2)
        self.assertIsNone(grade['parametros'])
        for row in AulaAgendada.objects.select_related('alocacao', 'slot'):
            self.assertEqual(row.professor_id, row.alocacao.professor_id)
            self.assertTrue(Disponibilidade.objects.filter(professor_id=row.professor_id, slot=row.slot).exists())
        # Nova sessão lê do banco; não depende de cache no navegador.
        fresh = self.login(coord.email, coord.papel)
        self.assertEqual(len(fresh.get('/api/ui/estado/').data['ultima_execucao']['grade']), 2)
        self.assertEqual(coord_client.delete(f'/api/ui/registros/slots/{slots[0]}/').status_code, 400)
        aid = Alocacao.objects.get().pk
        self.assertEqual(coord_client.delete(f'/api/ui/registros/allocations/{aid}/').status_code, 400)
        self.assertEqual(AulaAgendada.objects.count(), 2)
        # Retirada de disponibilidade só afeta gerações futuras.
        prof_client.put('/api/ui/disponibilidade/', {'email': prof.email, 'slotIds': slots[:1]}, format='json')
        fail = coord_client.post('/api/execucoes/gerar/', payload, format='json')
        self.assertEqual(fail.status_code, 422)
        self.assertTrue(fail.data['diagnosticos'])
        self.assertEqual(AulaAgendada.objects.count(), 2)

    def test_crud_edicao_duracao_e_exclusao_sem_historico(self):
        prof = self.account('prof@orbe.test', 'PROFESSOR')
        state = self.save(self.client, 'slots', {'dia': 'Sábado', 'turno': 'Manhã', 'inicio': '08:00', 'duracao': '50'})
        sid = state['slots'][0]['id']
        state = self.save(self.client, 'slots', {'dia': 'Sábado', 'turno': 'Manhã', 'inicio': '08:00', 'duracao': '40'}, sid)
        self.assertEqual(state['slots'][0]['duracao'], '40')
        self.save(self.client, 'slots', {'dia': 'Sábado', 'turno': 'Manhã', 'inicio': '08:10', 'duracao': '40'}, sid)
        self.assertEqual(Slot.objects.get().periodo_aula.hora_inicio.minute, 10)
        self.save(self.client, 'academic', {'tipo': 'Curso', 'nome': 'Curso', 'detalhes': 'Ensino Médio'})
        self.save(self.client, 'academic', {'tipo': 'Disciplina', 'nome': 'Disciplina'})
        self.save(self.client, 'academic', {'tipo': 'Turma', 'nome': '1 A', 'curso': 'Curso', 'turno': 'Manhã', 'qtd_alunos': '20'})
        tid, did, cid = Turma.objects.get().pk, Disciplina.objects.get().pk, Curso.objects.get().pk
        self.save(self.client, 'academic', {'tipo': 'Disciplina', 'nome': 'Nome alterado'}, f'disc-{did}')
        self.save(self.client, 'academic', {'tipo': 'Turma', 'nome': '1 B', 'curso': 'Curso', 'turno': 'Manhã', 'qtd_alunos': '25'}, f'turma-{tid}')
        self.assertEqual(Turma.objects.get().qtd_alunos, 25)
        self.save(self.client, 'allocations', {'professor': prof.email, 'materia': f'disc-{did}', 'turma': f'turma-{tid}', 'aulas': '1'})
        aid = Alocacao.objects.get().pk
        self.save(self.client, 'allocations', {'professor': prof.email, 'materia': f'disc-{did}', 'turma': f'turma-{tid}', 'aulas': '2'}, str(aid))
        self.assertEqual(Alocacao.objects.get().aulas_semana, 2)
        for section, rid in [('allocations', aid), ('academic', f'turma-{tid}'), ('academic', f'disc-{did}'), ('academic', f'curso-{cid}'), ('slots', sid)]:
            r = self.client.delete(f'/api/ui/registros/{section}/{rid}/')
            self.assertEqual(r.status_code, 200, r.data)
        self.assertEqual(Slot.objects.count(), 0)
        self.assertEqual(PeriodoAula.objects.count(), 0)
        self.assertEqual(self.client.delete(f'/api/ui/contas/{prof.pk}/').status_code, 200)
        self.assertEqual(Professor.objects.count(), 0)

    def test_autorizacao_csrf_e_logout(self):
        prof = self.account('prof@orbe.test', 'PROFESSOR')
        anon = APIClient(enforce_csrf_checks=True)
        state = anon.get('/api/ui/estado/').data
        self.assertFalse(state['setup_required'])
        self.assertEqual(state['accounts'], [])
        self.assertEqual(anon.get('/api/usuarios/').status_code, 403)
        self.assertEqual(anon.post('/api/ui/login/', {'email': self.admin.email, 'password': 'teste123', 'role': 'ADMIN'}, format='json').status_code, 403)
        teacher = self.login(prof.email, prof.papel)
        for url in ['/api/ui/contas/', '/api/disciplinas/', '/api/ui/registros/academic/', '/api/execucoes/gerar/']:
            self.assertEqual(teacher.post(url, {}, format='json').status_code, 403)
        self.assertEqual(teacher.get('/api/execucoes/').status_code, 403)
        self.assertEqual(teacher.put('/api/ui/disponibilidade/', {'email': 'outro@orbe.test', 'slotIds': []}, format='json').status_code, 403)
        self.assertEqual(teacher.post('/api/ui/logout/', {}, format='json').status_code, 200)
        self.assertIsNone(teacher.get('/api/ui/estado/').data['current_user'])

    def test_nome_edicao_conta_e_redefinicao_de_senha(self):
        prof = self.account('prof@orbe.test', 'PROFESSOR', 'Maria Oliveira')
        self.assertEqual(prof.nome, 'Maria Oliveira')
        r = self.client.put(f'/api/ui/contas/{prof.pk}/', {'name': 'Maria Souza', 'email': prof.email, 'password': 'nova123'}, format='json')
        self.assertEqual(r.status_code, 200, r.data)
        prof.refresh_from_db()
        self.assertEqual(prof.nome, 'Maria Souza')
        self.assertTrue(check_password('nova123', prof.senha_hash))
        self.login(prof.email, prof.papel, 'nova123')

    def test_validacao_slots_e_patch_rest(self):
        self.save(self.client, 'slots', {'dia': 'Segunda-feira', 'turno': 'Manhã', 'inicio': '08:00', 'duracao': '50'})
        bad = self.client.post('/api/ui/registros/slots/', {'dia': 'Segunda-feira', 'turno': 'Noite', 'inicio': '08:10', 'duracao': '50'}, format='json')
        self.assertEqual(bad.status_code, 400)
        pa = PeriodoAula.objects.get()
        self.assertEqual(self.client.patch(f'/api/periodos-aula/{pa.pk}/', {'duracao_min': 40}, format='json').status_code, 200)
        self.save(self.client, 'slots', {'dia': 'Segunda-feira', 'turno': 'Manhã', 'inicio': '09:00', 'duracao': '50'})
        self.assertEqual(self.client.patch(f'/api/periodos-aula/{pa.pk}/', {'duracao_min': 90}, format='json').status_code, 400)
        pa.refresh_from_db()
        self.assertEqual(pa.duracao_min, 40)

    def test_disponibilidade_invalida_nao_apaga_registros(self):
        prof = self.account('prof@orbe.test', 'PROFESSOR')
        state = self.save(self.client, 'slots', {'dia': 'Segunda-feira', 'turno': 'Manhã', 'inicio': '08:00', 'duracao': '50'})
        teacher = self.login(prof.email, prof.papel)
        teacher.put('/api/ui/disponibilidade/', {'email': prof.email, 'slotIds': [state['slots'][0]['id']]}, format='json')
        response = teacher.put('/api/ui/disponibilidade/', {'email': prof.email, 'slotIds': ['99999']}, format='json')
        self.assertEqual(response.status_code, 400)
        self.assertEqual(Disponibilidade.objects.count(), 1)
