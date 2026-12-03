import json
import os
from urllib.request import Request, urlopen

def rpc(method, params):
    url = os.environ['CHAIN_RPC_URL']
    payload = json.dumps({'jsonrpc': '2.0', 'id': 1, 'method': method, 'params': params}).encode()
    request = Request(url, payload, {'Content-Type': 'application/json'})
    with urlopen(request, timeout=15) as response:
        data = json.load(response)
    if 'error' in data:
        raise ValueError(data['error']['message'])
    return data['result']


def anchor(proof):
    from eth_account import Account
    from eth_utils import keccak, to_checksum_address

    key = os.environ['CHAIN_RELAYER_PRIVATE_KEY']
    contract = to_checksum_address(os.environ['CHAIN_CONTRACT_ADDRESS'])
    account = Account.from_key(key)
    chain_id = int(rpc('eth_chainId', []), 16)
    if chain_id != int(os.environ.get('CHAIN_ID', '11155111')):
        raise ValueError('Blockchain сүлжээний ID тохирохгүй байна.')
    if rpc('eth_getCode', [contract, 'latest']) == '0x':
        raise ValueError('ProofRegistry гэрээ олдсонгүй.')
    data = keccak(text='anchor(bytes32)')[:4] + bytes.fromhex(proof.digest)
    transaction = {
        'chainId': chain_id, 'nonce': int(rpc('eth_getTransactionCount', [account.address, 'pending']), 16),
        'to': contract, 'value': 0, 'gas': 120000,
        'gasPrice': int(rpc('eth_gasPrice', []), 16), 'data': data,
    }
    signed = Account.sign_transaction(transaction, key)
    proof.tx_hash = rpc('eth_sendRawTransaction', ['0x' + bytes(signed.raw_transaction).hex()])
    proof.chain_id = chain_id
    proof.contract_address = contract
    proof.relayer_address = account.address
    proof.save(update_fields=['tx_hash', 'chain_id', 'contract_address', 'relayer_address'])


def chain_status(proof):
    if not proof.tx_hash:
        return 'NOT_ANCHORED'
    if not os.environ.get('CHAIN_RPC_URL'):
        return 'UNAVAILABLE'
    from eth_utils import keccak

    if int(rpc('eth_chainId', []), 16) != proof.chain_id:
        return 'WRONG_NETWORK'
    receipt = rpc('eth_getTransactionReceipt', [proof.tx_hash])
    if not receipt:
        return 'PENDING'
    transaction = rpc('eth_getTransactionByHash', [proof.tx_hash])
    expected = '0x' + (keccak(text='anchor(bytes32)')[:4] + bytes.fromhex(proof.digest)).hex()
    if (receipt['status'] != '0x1' or not transaction or
            (transaction.get('from') or '').lower() != proof.relayer_address.lower() or
            (transaction.get('to') or '').lower() != proof.contract_address.lower() or
            transaction['input'].lower() != expected.lower()):
        return 'MISMATCH'
    selector = keccak(text='anchored(bytes32)')[:4] + bytes.fromhex(proof.digest)
    stored = rpc('eth_call', [{'to': proof.contract_address, 'data': '0x' + selector.hex()}, 'latest'])
    if int(stored, 16) != 1:
        return 'MISMATCH'
    return 'CONFIRMED'
