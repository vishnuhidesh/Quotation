from decimal import Decimal
import django.core.validators
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("quotations", "0001_initial"),
    ]

    operations = [
        migrations.AlterField(
            model_name="costitem",
            name="amount",
            field=models.DecimalField(
                decimal_places=2,
                max_digits=12,
                validators=[
                    django.core.validators.MinValueValidator(
                        Decimal("0.00"),
                        message="Amount cannot be negative.",
                    )
                ],
            ),
        ),
    ]
