import app

def test_digest_flags_unvalued():
    d = app.digest_id(app.MOCK_WALLET)
    assert "1,284.52" in d
    assert "SOL2" in d and "tiruan" in d
    assert "Naik terbanyak: SOL" in d

def test_addr_validation():
    assert app.SOLANA_ADDR.match("11111111111111111111111111111111")
    assert not app.SOLANA_ADDR.match("not an address!")

if __name__ == "__main__":
    test_digest_flags_unvalued(); test_addr_validation()
    print("OK 2 tests")
