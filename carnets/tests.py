from django.contrib.auth.models import User, Group
from django.core.management import call_command
from django.test import TestCase

PW = "ClaveMuySegura#2026"

class T(TestCase):
    def setUp(self):
        call_command("crear_roles")
        self.adm = User.objects.create_user("admin1", "a@x.cl", PW)
        self.adm.groups.add(Group.objects.get(name="Administrador"))
        self.sol = User.objects.create_user("sol1", "s@x.cl", PW)
        self.sol.groups.add(Group.objects.get(name="Solicitante"))

    def test_admin_crea_operador(self):
        self.client.force_login(self.adm)
        r = self.client.post("/usuarios/nuevo/", {"username":"op1","first_name":"Ana","last_name":"Paz",
            "email":"op@x.cl","password1":PW+"zz","password2":PW+"zz","rol":"Operador"})
        self.assertEqual(r.status_code, 302, getattr(r,"context",None) and r.context["form"].errors)
        u = User.objects.get(username="op1")
        self.assertEqual([g.name for g in u.groups.all()], ["Operador"])
        self.assertTrue(u.has_perm("carnets.cambiar_estado_solicitud"))
        self.assertFalse(u.has_perm("auth.add_user"))

    def test_cambiar_rol_reemplaza(self):
        self.client.force_login(self.adm)
        r = self.client.post(f"/usuarios/{self.sol.pk}/editar/", {"first_name":"","last_name":"","email":"s@x.cl",
            "is_active":"on","rol":"Operador"})
        self.assertEqual(r.status_code, 302)
        self.assertEqual([g.name for g in self.sol.groups.all()], ["Operador"])

    def test_no_admin_no_accede(self):
        self.client.force_login(self.sol)
        self.assertEqual(self.client.get("/usuarios/").status_code, 403)
        self.assertEqual(self.client.post("/usuarios/nuevo/", {}).status_code, 403)
        op = User.objects.create_user("op2","o@x.cl",PW); op.groups.add(Group.objects.get(name="Operador"))
        self.client.force_login(op)
        self.assertEqual(self.client.get("/usuarios/").status_code, 403)

    def test_anonimo_redirige(self):
        self.assertEqual(self.client.get("/usuarios/").status_code, 302)

    def test_ultimo_admin_protegido(self):
        self.client.force_login(self.adm)
        r = self.client.post(f"/usuarios/{self.adm.pk}/activar/")
        self.adm.refresh_from_db(); self.assertTrue(self.adm.is_active)
        r = self.client.post(f"/usuarios/{self.adm.pk}/editar/", {"first_name":"","last_name":"","email":"a@x.cl","is_active":"on","rol":"Solicitante"})
        self.assertEqual([g.name for g in self.adm.groups.all()], ["Administrador"])

    def test_desactivar_y_login(self):
        self.client.force_login(self.adm)
        self.client.post(f"/usuarios/{self.sol.pk}/activar/")
        self.sol.refresh_from_db(); self.assertFalse(self.sol.is_active)
        self.client.logout()
        self.assertFalse(self.client.login(username="sol1", password=PW))

    def test_listas_y_forms(self):
        self.client.force_login(self.adm)
        for url in ("/usuarios/","/usuarios/nuevo/",f"/usuarios/{self.sol.pk}/editar/","/carnets/"):
            self.assertEqual(self.client.get(url).status_code, 200, url)
        self.assertContains(self.client.get("/carnets/"), "Usuarios")
