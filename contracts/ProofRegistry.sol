// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

contract ProofRegistry {
    mapping(bytes32 => bool) public anchored;

    event Anchored(bytes32 indexed digest, address indexed submitter);

    function anchor(bytes32 digest) external {
        require(!anchored[digest], "Already anchored");
        anchored[digest] = true;
        emit Anchored(digest, msg.sender);
    }
}
