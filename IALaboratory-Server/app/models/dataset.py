# app/models/dataset.py
from app.extensions import db
from app.models.sqltypes import JSONBCompat as PGJSON



class Dataset(db.Model):
    __tablename__ = "datasets"

    dataset_id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.user_id"), nullable=False)

    name = db.Column(db.String(120), nullable=False)
    file_path = db.Column(db.Text, nullable=False)
    target_col = db.Column(db.String(128))

    # NE PAS utiliser 'metadata' comme nom d'attribut.
    # On garde le nom de colonne SQL 'metadata' pour compat DB/API,
    # mais le nom d'attribut Python devient 'meta'.
    meta = db.Column("metadata", PGJSON, nullable=True)

    status     = db.Column(db.String(50)) 

    created_at = db.Column(db.DateTime(timezone=True), server_default=db.func.now())

    # Relations
    user = db.relationship("User", back_populates="datasets")
    preprocessings = db.relationship(
        "Preprocessing", back_populates="dataset", cascade="all, delete-orphan"
    )
    info = db.relationship(
        "InfoDataset", back_populates="dataset", uselist=False, cascade="all, delete-orphan"
    )


class Preprocessing(db.Model):
    __tablename__ = "preprocessing"

    preprocess_id = db.Column(db.Integer, primary_key=True)
    dataset_id = db.Column(db.Integer, db.ForeignKey("datasets.dataset_id"), nullable=False)

    
    remove_columns   = db.Column(PGJSON, nullable=True)
    convert_numeric  = db.Column(db.Boolean, default=False)
    handle_nulls     = db.Column(db.String(50), nullable=True)
    encoding         = db.Column(db.String(50), nullable=True)
    outlier_method   = db.Column(db.String(50), nullable=True)
    outlier_columns  = db.Column(PGJSON, nullable=True)
    oversampling     = db.Column(db.String(50), nullable=True)
    output_file_path = db.Column(db.Text, nullable=True)
    applied_at       = db.Column(db.DateTime(timezone=True), nullable=True)

    dataset = db.relationship("Dataset", back_populates="preprocessings")


class InfoDataset(db.Model):
    __tablename__ = "info_dataset"  

    info_id = db.Column(db.Integer, primary_key=True)
    dataset_id = db.Column(db.Integer, db.ForeignKey("datasets.dataset_id"), nullable=False)
    source = db.Column(db.String(20), default="raw")

    n_rows = db.Column(db.Integer, nullable=True)
    n_columns = db.Column(db.Integer, nullable=True)


    columns_overview = db.Column(PGJSON, nullable=True)          
    numeric_stats = db.Column(PGJSON, nullable=True)              
    missing_values = db.Column(PGJSON, nullable=True)             
    duplicated_rows = db.Column(db.Integer, nullable=True)       
    categorical_distribution = db.Column(PGJSON, nullable=True) 
    memory_usage_mb = db.Column(db.Float, nullable=True)

    created_at = db.Column(db.DateTime(timezone=True),
                       server_default=db.func.now(),
                       nullable=False)

    dataset = db.relationship("Dataset", back_populates="info")