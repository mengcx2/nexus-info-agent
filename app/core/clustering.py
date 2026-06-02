import numpy as np
import pickle
import os
from typing import List, Dict
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.cluster import KMeans
from app.config import settings


class TextClustering:
    def __init__(self):
        self.vectorizer = TfidfVectorizer(max_features=500, stop_words="english")
        self.kmeans = None
        self.model_path = os.path.join(settings.PROJECT_ROOT, "data", "clustering_model.pkl")
        self.n_clusters = 2

    def cluster(self, articles: List[Dict]) -> List[int]:
        texts = [a.get("title", "") + " " + a.get("summary", "") for a in articles]
        if len(texts) < 3:
            return [-1] * len(articles)

        try:
            X = self.vectorizer.fit_transform(texts)
            self.n_clusters = max(2, min(len(articles) // 5, 10))
            self.kmeans = KMeans(n_clusters=self.n_clusters, random_state=42, n_init=10)
            labels = self.kmeans.fit_predict(X)
            return labels.tolist()
        except Exception:
            return [-1] * len(articles)

    def get_cluster_keywords(self, articles: List[Dict], labels: List[int]) -> Dict[int, List[str]]:
        feature_names = self.vectorizer.get_feature_names_out()
        cluster_keywords = {}
        for cluster_id in set(labels):
            if cluster_id == -1:
                continue
            indices = [i for i, l in enumerate(labels) if l == cluster_id]
            cluster_texts = [articles[i].get("title", "") + " " + articles[i].get("summary", "") for i in indices]
            if cluster_texts:
                X = self.vectorizer.transform(cluster_texts)
                tfidf_sum = X.sum(axis=0).A1
                top_indices = tfidf_sum.argsort()[-5:][::-1]
                keywords = [feature_names[i] for i in top_indices]
                cluster_keywords[cluster_id] = keywords
        return cluster_keywords

    def save_model(self):
        try:
            if self.kmeans and self.vectorizer:
                with open(self.model_path, "wb") as f:
                    pickle.dump({"kmeans": self.kmeans, "vectorizer": self.vectorizer}, f)
        except Exception:
            pass

    def load_model(self) -> bool:
        if not os.path.exists(self.model_path):
            return False
        try:
            with open(self.model_path, "rb") as f:
                data = pickle.load(f)
                self.kmeans = data["kmeans"]
                self.vectorizer = data["vectorizer"]
            return True
        except Exception:
            return False


text_clustering = TextClustering()
