import numpy as np
import pandas as pd
from sklearn.preprocessing import StandardScaler
from sklearn.manifold import TSNE
from sklearn.cluster import DBSCAN


def compute_embedding_and_clustering(df, genre_col='Genre', eps=5.0, min_samples=10, random_seed=None):
    """
    Compute TSNE embedding and DBSCAN clustering for the given dataframe.
    Returns: df_embedding (with tsne_1, tsne_2, cluster columns), labels (cluster labels)
    """
    # Prepare features: bpm, camelot_x, camelot_y + one-hot genre
    df['genre_for_feat'] = df[genre_col].fillna('Unknown').astype(str)
    genre_dummies = pd.get_dummies(df['genre_for_feat'], prefix='Genre')
    features = pd.concat([df[['BPM','camelot_x','camelot_y']], genre_dummies], axis=1)
    features = features.dropna()
    scaler = StandardScaler()
    X = scaler.fit_transform(features)

    # TSNE embedding
    if random_seed is None:
        import time
        random_seed = int(time.time()) % 10000
    tsne = TSNE(n_components=2, random_state=random_seed, init='pca', learning_rate='auto')
    X_tsne = tsne.fit_transform(X)

    # Map results back to dataframe
    df_embedding = df.loc[features.index].copy()
    df_embedding['tsne_1'] = X_tsne[:,0]
    df_embedding['tsne_2'] = X_tsne[:,1]

    # DBSCAN clustering
    cl = DBSCAN(eps=eps, min_samples=min_samples)
    labels = cl.fit_predict(X_tsne)
    df_embedding['cluster'] = labels
    return df_embedding, labels
