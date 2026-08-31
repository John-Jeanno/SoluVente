from decimal import Decimal

from django.db import migrations, models
import django.db.models.deletion
import django.utils.timezone

import laverie.models


class Migration(migrations.Migration):

    initial = True

    dependencies = []

    operations = [
        migrations.CreateModel(
            name='CategorieVehicule',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('nom', models.CharField(max_length=100, unique=True, verbose_name='Catégorie')),
                ('description', models.TextField(blank=True, verbose_name='Description')),
                ('actif', models.BooleanField(default=True, verbose_name='Active')),
            ],
            options={
                'verbose_name': 'Catégorie de véhicule',
                'verbose_name_plural': 'Catégories de véhicules',
                'ordering': ['nom'],
            },
        ),
        migrations.CreateModel(
            name='ProprietaireVehicule',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('nom_complet', models.CharField(max_length=150, verbose_name='Nom complet')),
                ('telephone', models.CharField(max_length=20, verbose_name='Téléphone')),
                ('email', models.EmailField(blank=True, max_length=254, verbose_name='Email')),
                ('adresse', models.CharField(blank=True, max_length=255, verbose_name='Adresse')),
                ('notes', models.TextField(blank=True, verbose_name='Notes')),
                ('created_at', models.DateTimeField(auto_now_add=True, verbose_name='Créé le')),
            ],
            options={
                'verbose_name': 'Propriétaire de véhicule',
                'verbose_name_plural': 'Propriétaires de véhicules',
                'ordering': ['nom_complet'],
            },
        ),
        migrations.CreateModel(
            name='TarifLavage',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('type_service', models.CharField(choices=[('EXTERIEUR', 'Lavage extérieur'), ('INTERIEUR', 'Nettoyage intérieur'), ('COMPLET', 'Lavage complet'), ('PREMIUM', 'Lavage premium')], max_length=20, verbose_name='Type de service')),
                ('prix', models.DecimalField(decimal_places=2, max_digits=10, verbose_name='Prix de lavage (FCFA)')),
                ('duree_estimee_minutes', models.PositiveIntegerField(default=30, verbose_name='Durée estimée (minutes)')),
                ('actif', models.BooleanField(default=True, verbose_name='Actif')),
                ('categorie', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='tarifs', to='laverie.categorievehicule', verbose_name='Catégorie véhicule')),
            ],
            options={
                'verbose_name': 'Tarif de lavage',
                'verbose_name_plural': 'Tarifs de lavage',
                'ordering': ['categorie__nom', 'type_service'],
            },
        ),
        migrations.CreateModel(
            name='Vehicule',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('immatriculation', models.CharField(max_length=30, unique=True, verbose_name='Immatriculation')),
                ('marque', models.CharField(max_length=100, verbose_name='Marque')),
                ('modele', models.CharField(max_length=100, verbose_name='Modèle')),
                ('couleur', models.CharField(blank=True, max_length=50, verbose_name='Couleur')),
                ('annee', models.PositiveIntegerField(blank=True, null=True, verbose_name='Année')),
                ('notes', models.TextField(blank=True, verbose_name='Notes')),
                ('actif', models.BooleanField(default=True, verbose_name='Actif')),
                ('created_at', models.DateTimeField(auto_now_add=True, verbose_name='Créé le')),
                ('categorie', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='vehicules', to='laverie.categorievehicule', verbose_name='Catégorie')),
                ('proprietaire', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='vehicules', to='laverie.proprietairevehicule', verbose_name='Propriétaire')),
            ],
            options={
                'verbose_name': 'Véhicule',
                'verbose_name_plural': 'Véhicules',
                'ordering': ['immatriculation'],
            },
        ),
        migrations.CreateModel(
            name='LavageVehicule',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('reference', models.CharField(default=laverie.models.generate_lavage_reference, max_length=30, unique=True, verbose_name='Référence')),
                ('date_reception', models.DateTimeField(default=django.utils.timezone.now, verbose_name='Date de réception')),
                ('date_fin', models.DateTimeField(blank=True, null=True, verbose_name='Date de fin')),
                ('statut', models.CharField(choices=[('RECU', 'Reçu'), ('EN_COURS', 'En cours'), ('TERMINE', 'Terminé'), ('LIVRE', 'Livré')], default='RECU', max_length=20, verbose_name='Statut')),
                ('mode_paiement', models.CharField(choices=[('ESP', 'Espèces'), ('CB', 'Carte bancaire'), ('CHQ', 'Chèque'), ('OM', 'Orange Money'), ('WAV', 'Wave')], default='ESP', max_length=3, verbose_name='Mode de paiement')),
                ('prix_applique', models.DecimalField(decimal_places=2, default=Decimal('0.00'), max_digits=10, verbose_name='Prix appliqué (FCFA)')),
                ('observations', models.TextField(blank=True, verbose_name='Observations')),
                ('created_at', models.DateTimeField(auto_now_add=True, verbose_name='Créé le')),
                ('tarif', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='lavages', to='laverie.tariflavage', verbose_name='Tarif appliqué')),
                ('vehicule', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='lavages', to='laverie.vehicule', verbose_name='Véhicule')),
            ],
            options={
                'verbose_name': 'Lavage véhicule',
                'verbose_name_plural': 'Lavages véhicules',
                'ordering': ['-date_reception'],
            },
        ),
        migrations.AddConstraint(
            model_name='tariflavage',
            constraint=models.UniqueConstraint(fields=('categorie', 'type_service'), name='unique_tarif_lavage_par_categorie_service'),
        ),
    ]