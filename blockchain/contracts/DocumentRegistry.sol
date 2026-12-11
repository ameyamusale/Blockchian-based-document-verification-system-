// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;
contract DocumentRegistry {
    struct Registration { address registrar; uint64 timestamp; }
    mapping(bytes32 => Registration) private records;
    event Registered(bytes32 indexed digest, address indexed registrar);
    function register(bytes32 digest) external {
        require(records[digest].registrar == address(0), "Already registered");
        records[digest] = Registration(msg.sender, uint64(block.timestamp));
        emit Registered(digest, msg.sender);
    }
    function lookup(bytes32 digest) external view returns(bool, address, uint64) {
        Registration memory r = records[digest];
        return (r.registrar != address(0), r.registrar, r.timestamp);
    }
}
