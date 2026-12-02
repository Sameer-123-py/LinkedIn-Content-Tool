from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('poster', '0001_initial'),
    ]

    operations = [
        migrations.AlterField(
            model_name='linkedinaccount',
            name='linkedin_urn',
            field=models.CharField(blank=True, default=None, max_length=255, null=True),
        ),
    ]