from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from .models import Articulo, Comentario

# Create your tests here.
class PruebasArticulos(TestCase):
    @classmethod
    def setUpTestData(cls):
        Usuario = get_user_model()
        cls.autora = Usuario.objects.create_user(
            username="autora", email="autora@ejemplo.mx", password="Clave-segura-2026"
        )
        cls.otro = Usuario.objects.create_user(
            username="otro", email="otro@ejemplo.mx", password="Clave-segura-2026"
        )
        cls.articulo = Articulo.objects.create(
            titulo="Un buen título", cuerpo="Texto del artículo.", autor=cls.autora
        )
        cls.articulo_otro = Articulo.objects.create(
            titulo="Artículo ajeno", cuerpo="Texto de otro.", autor=cls.otro
        )

    def test_modelo(self):
        self.assertEqual(str(self.articulo), "Un buen título")
        self.assertEqual(
            self.articulo.get_absolute_url(), f"/articulos/{self.articulo.pk}/"
        )

    def test_lista_publica(self):
        respuesta = self.client.get(reverse("articulo_lista"))
        self.assertEqual(respuesta.status_code, 200)
        self.assertTemplateUsed(respuesta, "articulos/lista.html")
        self.assertContains(respuesta, "Un buen título")

    def test_detalle_publico(self):
        respuesta = self.client.get(self.articulo.get_absolute_url())
        self.assertEqual(respuesta.status_code, 200)
        self.assertContains(respuesta, "Texto del artículo.")
        self.assertNotContains(respuesta, "Editar")

    def test_mis_articulos_requiere_sesion(self):
        respuesta = self.client.get(reverse("articulo_mios"))
        self.assertRedirects(
            respuesta, f"{reverse('login')}?next={reverse('articulo_mios')}"
        )

    def test_mis_articulos_solo_muestra_propios(self):
        self.client.force_login(self.autora)
        respuesta = self.client.get(reverse("articulo_mios"))
        self.assertEqual(respuesta.status_code, 200)
        self.assertTemplateUsed(respuesta, "articulos/mios.html")
        self.assertContains(respuesta, "Un buen título")
        self.assertNotContains(respuesta, "Artículo ajeno")

    def test_crear_requiere_sesion(self):
        respuesta = self.client.get(reverse("articulo_nuevo"))
        self.assertRedirects(
            respuesta, f"{reverse('login')}?next={reverse('articulo_nuevo')}"
        )

    def test_crear_asigna_autor(self):
        self.client.force_login(self.otro)
        respuesta = self.client.post(
            reverse("articulo_nuevo"), {"titulo": "Nuevo", "cuerpo": "Hola."}
        )
        nuevo = Articulo.objects.get(titulo="Nuevo")
        self.assertRedirects(respuesta, nuevo.get_absolute_url())
        self.assertEqual(nuevo.autor, self.otro)

    def test_autor_puede_editar(self):
        self.client.force_login(self.autora)
        respuesta = self.client.post(
            reverse("articulo_editar", args=[self.articulo.pk]),
            {"titulo": "Título corregido", "cuerpo": "Texto del artículo."},
        )
        self.assertRedirects(respuesta, self.articulo.get_absolute_url())
        self.articulo.refresh_from_db()
        self.assertEqual(self.articulo.titulo, "Título corregido")

    def test_otro_usuario_no_puede_editar(self):
        self.client.force_login(self.otro)
        respuesta = self.client.get(reverse("articulo_editar", args=[self.articulo.pk]))
        self.assertEqual(respuesta.status_code, 403)

    def test_otro_usuario_no_puede_eliminar(self):
        self.client.force_login(self.otro)
        respuesta = self.client.post(
            reverse("articulo_eliminar", args=[self.articulo.pk])
        )
        self.assertEqual(respuesta.status_code, 403)
        self.assertTrue(Articulo.objects.filter(pk=self.articulo.pk).exists())

    def test_autor_puede_eliminar(self):
        self.client.force_login(self.autora)
        respuesta = self.client.post(
            reverse("articulo_eliminar", args=[self.articulo.pk])
        )
        self.assertRedirects(respuesta, reverse("articulo_lista"))
        self.assertFalse(Articulo.objects.filter(pk=self.articulo.pk).exists())


class PruebasComentarios(TestCase):
    @classmethod
    def setUpTestData(cls):
        Usuario = get_user_model()
        cls.autora = Usuario.objects.create_user(
            username="autora", email="autora@ejemplo.mx", password="Clave-segura-2026"
        )
        cls.lector = Usuario.objects.create_user(
            username="lector", email="lector@ejemplo.mx", password="Clave-segura-2026"
        )
        cls.articulo = Articulo.objects.create(
            titulo="Un buen título", cuerpo="Texto del artículo.", autor=cls.autora
        )
        cls.comentario = Comentario.objects.create(
            articulo=cls.articulo, comentario="Muy buen artículo.", autor=cls.lector
        )

    def test_modelo_comentario(self):
        self.assertEqual(str(self.comentario), "Muy buen artículo.")
        self.assertEqual(
            self.comentario.get_absolute_url(), self.articulo.get_absolute_url()
        )

    def test_comentarios_visibles_en_detalle_y_contador_en_lista(self):
        respuesta_detalle = self.client.get(self.articulo.get_absolute_url())
        self.assertContains(respuesta_detalle, "Muy buen artículo.")
        respuesta_lista = self.client.get(reverse("articulo_lista"))
        self.assertContains(respuesta_lista, "1 comentario")

    def test_comentar_requiere_sesion(self):
        url = reverse("articulo_comentar", args=[self.articulo.pk])
        respuesta = self.client.post(url, {"comentario": "Sin sesión"})
        self.assertRedirects(respuesta, f"{reverse('login')}?next={url}")

    def test_comentar_solo_acepta_post(self):
        self.client.force_login(self.lector)
        respuesta = self.client.get(
            reverse("articulo_comentar", args=[self.articulo.pk])
        )
        self.assertEqual(respuesta.status_code, 405)

    def test_usuario_puede_comentar(self):
        self.client.force_login(self.autora)
        respuesta = self.client.post(
            reverse("articulo_comentar", args=[self.articulo.pk]),
            {"comentario": "Gracias por leer."},
        )
        self.assertRedirects(respuesta, self.articulo.get_absolute_url())
        self.assertTrue(
            Comentario.objects.filter(
                articulo=self.articulo,
                autor=self.autora,
                comentario="Gracias por leer.",
            ).exists()
        )

    def test_autor_puede_eliminar_su_comentario(self):
        self.client.force_login(self.lector)
        respuesta = self.client.post(
            reverse("comentario_eliminar", args=[self.comentario.pk])
        )
        self.assertRedirects(respuesta, self.articulo.get_absolute_url())
        self.assertFalse(Comentario.objects.filter(pk=self.comentario.pk).exists())

    def test_otro_usuario_no_puede_eliminar_comentario_ajeno(self):
        self.client.force_login(self.autora)
        respuesta = self.client.post(
            reverse("comentario_eliminar", args=[self.comentario.pk])
        )
        self.assertEqual(respuesta.status_code, 403)
        self.assertTrue(Comentario.objects.filter(pk=self.comentario.pk).exists())