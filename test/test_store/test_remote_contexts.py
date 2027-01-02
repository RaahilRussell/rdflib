from unittest.mock import patch

import pytest

from rdflib import Dataset, Literal, Namespace
from rdflib.contrib.rdf4j import has_httpx
from rdflib.plugins.stores.rdf4j import RDF4JStore
from rdflib.plugins.stores.sparqlstore import SPARQLStore, SPARQLUpdateStore

EX = Namespace("https://example.org/")


@pytest.mark.parametrize("store_type", [SPARQLStore, SPARQLUpdateStore])
def test_contexts_returns_each_matching_graph_once(store_type):
    source = Dataset()
    source.graph(EX.g1).add((EX.s, EX.p, EX.a))
    source.graph(EX.g1).add((EX.s, EX.p, EX.b))
    source.graph(EX.g2).add((EX.s, EX.p, EX.a))
    source.graph(EX.g3).add((EX.s, EX.other, EX.a))

    store = store_type()
    with patch.object(store, "_query", side_effect=source.query):
        assert sorted(store.contexts((EX.s, EX.p, None))) == [EX.g1, EX.g2]


@pytest.mark.skipif(not has_httpx, reason="RDF4J requires httpx2")
@pytest.mark.parametrize("value", [Literal(False), Literal(0), Literal("")])
def test_rdf4j_contexts_preserves_falsy_literals(value: Literal) -> None:
    source = Dataset()
    source.graph(EX.g1).add((EX.s, EX.p, value))
    source.graph(EX.g2).add((EX.s, EX.p, EX.other))

    with patch("rdflib.plugins.stores.rdf4j.RDF4JClient") as client:
        repo = client.return_value.repositories.get.return_value
        repo.query.side_effect = source.query
        store = RDF4JStore("https://example.org", "test")
        assert [g.identifier for g in store.contexts((EX.s, EX.p, value))] == [EX.g1]
