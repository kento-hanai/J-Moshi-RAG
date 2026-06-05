from j_moshi_rag import InMemoryRetriever, JMoshiRAGPipeline, MockJMoshiGenerator, RetrievalResult


def test_pipeline_injects_retrieved_japanese_reference_text():
    retriever = InMemoryRetriever(
        [
            RetrievalResult(
                text="自己効力感は目標達成の見込みに影響する。",
                source_id="paper-001",
                score=0.91,
            ),
            RetrievalResult(
                text="選択肢が多すぎると意思決定が難しくなることがある。",
                source_id="paper-002",
                score=0.72,
            ),
        ]
    )
    pipeline = JMoshiRAGPipeline(retriever=retriever, generator=MockJMoshiGenerator())

    result = pipeline.run("自己効力感について教えて", top_k=1)

    assert result.answer.startswith("[mock-j-moshi]")
    assert "参考情報では次のように説明されています" in result.answer
    assert "質問:\n" not in result.answer
    assert "質問:\n自己効力感について教えて" in result.prompt
    assert "自己効力感は目標達成の見込みに影響する。" in result.prompt
    assert result.references[0].source_id == "paper-001"


def test_pipeline_handles_empty_retrieval_results():
    pipeline = JMoshiRAGPipeline(
        retriever=InMemoryRetriever([]),
        generator=MockJMoshiGenerator(),
    )

    result = pipeline.run("未知の質問")

    assert "(参考情報なし)" in result.prompt
    assert "参考情報が見つかりませんでした" in result.answer
    assert result.references == ()
